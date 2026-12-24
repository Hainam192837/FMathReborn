import { h, select } from '../dom.js';
import { go } from '../router.js';
import { currentContest, get, language } from '../state.js';
import { memory, number, resultName, RESULTS, seconds, since } from '../words.js';
import { empty, pager, show } from './parts.js';

const wanted = { result: '', page: 1 };
let lastContest;

const state = (submission) => {
  if (submission.delayed) return ['wait', 'Chấm sau giờ thi'];
  if (!submission.graded) return ['wait', 'Đang chấm'];
  return [submission.result === 'AC' ? 'right' : submission.result === 'AB' ? 'skip' : 'wrong', resultName(submission.result)];
};

export default async function submissions(place) {
  const list = h('div', { class: 'sheet' });
  const paging = h('div');
  let again;

  // During a contest only what was submitted to it
  const contest = currentContest();
  if (contest?.key !== lastContest) Object.assign(wanted, { result: '', page: 1 });
  lastContest = contest?.key;

  const load = () => show(list, () => get('/submissions', { ...wanted, contest: contest?.key }), draw);

  function draw(data) {
    clearTimeout(again);
    paging.replaceChildren(...[pager(data.page, data.pages, (page) => { wanted.page = page; load(); })].filter(Boolean));
    if (!data.items.length) {
      list.append(empty(wanted.result ? 'Không có bài nộp nào như vậy.' : contest ? 'Bạn chưa nộp bài nào trong cuộc thi này.' : 'Bạn chưa nộp bài nào.'));
      return;
    }
    list.append(h('table', { class: 'rows' }, h('tbody', {}, data.items.map(row))));
    if (data.items.some((item) => !item.graded && !item.delayed)) again = setTimeout(load, 2500);
  }

  const row = (submission) => {
    const [kind, words] = state(submission);
    const open = () => go('submission', { id: submission.id });
    return h(
      'tr',
      { onclick: open },
      h('td', { class: 'col-result' }, h('strong', { class: `ink-${kind}` }, words)),
      h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: (event) => { event.stopPropagation(); open(); } }, submission.name),
        !contest && h('small', {}, submission.contest ? submission.contest.name : submission.problem)),
      h('td', { class: 'col-number' }, submission.points === null ? '' : h('strong', {}, `${number(submission.points)}/${number(submission.max_points)}`)),
      h('td', { class: 'col-number' }, seconds(submission.time), h('small', {}, memory(submission.memory))),
      h('td', { class: 'col-when' }, since(submission.date), h('small', {}, language(submission.language).name)),
    );
  };

  const results = Object.keys(RESULTS).filter((code) => code !== 'SC').map((code) => [code, resultName(code)]);
  place.append(
    h('header', { class: 'title' }, h('div', {}, h('h1', {}, 'Bài nộp'), contest && h('p', { class: 'title__note' }, contest.name)), select('Kết quả', [['', 'Mọi kết quả'], ...results], wanted.result, (result) => { Object.assign(wanted, { result, page: 1 }); load(); })),
    list,
    paging,
  );
  await load();
  return () => clearTimeout(again);
}
