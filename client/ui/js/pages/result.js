/** The verdict of the judge: in the workspace while it comes in, and on the page of a submission. */

import { logo } from '../brand.js';
import { h } from '../dom.js';
import { get } from '../state.js';
import { memory, number, resultName, seconds } from '../words.js';

const KIND = { AC: 'right', SC: 'skip' };
const kind = (result) => KIND[result] ?? 'wrong';

export function cell(label, state, props = {}) {
  return h(props.onclick ? 'button' : 'span', { class: `cell cell-${state}`, ...props }, label);
}

function headline(submission) {
  if (submission.delayed) return ['wait', 'Đã nhận bài', 'Bài sẽ được chấm sau khi cuộc thi kết thúc.'];
  if (!submission.graded) {
    const done = submission.tests.length;
    return ['wait', submission.status === 'G' ? 'Đang chấm…' : 'Đang chờ chấm…', done ? `Đã chạy ${done} test.` : ''];
  }
  const { tests } = submission;
  if (submission.result === 'CE') return ['wrong', resultName('CE'), 'Trình biên dịch không hiểu code này:'];
  if (submission.result === 'IE') return ['wrong', resultName('IE'), 'Lỗi này không phải do bạn. Hãy nộp lại sau ít phút.'];
  if (submission.result === 'AB') return ['skip', resultName('AB'), ''];
  const right = tests.filter((test) => test.result === 'AC').length;
  if (submission.result === 'AC') {
    const isFull = submission.points >= submission.max_points;
    return ['right', isFull ? 'Đúng hết' : resultName('AC'), tests.length ? `Qua cả ${tests.length} test.` : ''];
  }
  const first = tests.find((test) => !['AC', 'SC'].includes(test.result));
  return ['wrong', resultName(submission.result), `Đúng ${right} trên ${tests.length} test.${first ? ` Sai đầu tiên ở test ${first.number}.` : ''}`];
}

const facts = (submission) =>
  h('dl', { class: 'facts' }, [
    ['Điểm', submission.points === null ? '' : `${number(submission.points)}/${number(submission.max_points)}`],
    ['Tổng thời gian', seconds(submission.time)],
    ['Bộ nhớ', memory(submission.memory)],
  ].filter(([, value]) => value).map(([name, value]) => h('div', {}, h('dt', {}, name), h('dd', {}, value))));

function cells(submission) {
  const draw = (tests) => h('div', { class: 'cells' }, tests.map((test) => cell(test.number, kind(test.result), { title: resultName(test.result) })));
  if (!submission.batches.length) return draw(submission.tests);
  return h('div', { class: 'batches' }, submission.batches.map((batch) =>
    h('div', { class: 'batch' }, h('span', {}, `Nhóm ${batch.number}`), draw(submission.tests.filter((test) => test.batch === batch.number)), h('strong', {}, `${number(batch.points)}/${number(batch.total)}`))));
}

/** `cheer` lets the finger rise: for the moment a solution turns out to be right, not for looking back at it. */
export function verdict(submission, { cheer = false } = {}) {
  const [state, words, more] = headline(submission);
  const isPerfect = state === 'right' && submission.points >= submission.max_points;
  return h(
    'section',
    { class: `verdict verdict-${state}`, 'aria-live': 'polite' },
    h('div', { class: 'verdict__top' },
      h('div', {}, h('h2', {}, words), more && h('p', {}, more)),
      submission.graded && facts(submission),
      cheer && isPerfect && logo('verdict__hand')),
    submission.tests.length > 0 && cells(submission),
    submission.message && h('pre', { class: 'verdict__message' }, submission.message),
  );
}

export function testTable(submission) {
  if (!submission.tests.length) return null;
  return h('table', { class: 'rows rows-tests' },
    h('thead', {}, h('tr', {}, h('th', { class: 'col-mark' }, 'Test'), h('th', {}, 'Kết quả'), h('th', { class: 'col-number' }, 'Thời gian'), h('th', { class: 'col-number' }, 'Bộ nhớ'), h('th', { class: 'col-number' }, 'Điểm'))),
    h('tbody', {}, submission.tests.map((test) => {
      const notes = [test.feedback, test.note, test.output && `In ra: ${test.output}`].filter(Boolean);
      return h('tr', {},
        h('td', { class: 'col-mark' }, test.number),
        h('td', {}, h('strong', { class: `ink-${kind(test.result)}` }, resultName(test.result)), notes.map((note) => h('pre', { class: 'rows__note' }, note))),
        h('td', { class: 'col-number' }, seconds(test.time)),
        h('td', { class: 'col-number' }, memory(test.memory)),
        h('td', { class: 'col-number' }, `${number(test.points)}/${number(test.total)}`));
    })));
}

/** Asks again and again until the judge is done. Returns a function that stops it. */
export function watch(id, tell, fail) {
  let waiting;
  let isLeft = false;
  const started = Date.now();
  const ask = async () => {
    try {
      const submission = await get(`/submissions/${id}`, { source: 'false' });
      if (isLeft) return;
      tell(submission);
      if (submission.graded || submission.delayed) return;
    } catch (failure) {
      if (isLeft) return;
      if (failure?.status && failure.status !== 429 && failure.status < 500) {
        fail(failure);
        return;
      }
    }
    const passed = Date.now() - started;
    waiting = setTimeout(ask, passed < 15000 ? 700 : passed < 60000 ? 1500 : 4000);
  };
  ask();
  return () => {
    isLeft = true;
    clearTimeout(waiting);
  };
}
