/** The scoreboard of a contest: a page of its own during the contest, and a part of the contest's page after it. */

import { button, fill, h, toast } from '../dom.js';
import { go } from '../router.js';
import { app, currentContest, get } from '../state.js';
import { atClock, clock, count, explain, score } from '../words.js';
import { empty, ratingClass, show } from './parts.js';

const AGAIN = 30000;

const KIND = { 'full-score': 'full', 'partial-score': 'part', 'failed-score': 'zero' };
/** "00:18:04" → "0:18:04" */
const shortTime = (time) => time?.replace(/^0(\d:)/, '$1') ?? '';

/** Medals are for the first three, once they have solved something. */
function place({ rank, points }) {
  const medal = points > 0 && ['1', '2', '3'].includes(rank);
  return h('span', { class: medal ? `medal medal-${rank}` : 'medal' }, rank);
}

function cell(data) {
  if (!data.has_data) return h('td', { class: 'mark-cell mark-none' }, '—');
  const isFirst = data.first && data.status === 'full-score';
  const notes = [isFirst && 'Giải đúng sớm nhất', data.penalty && `${data.penalty} lần sai trước đó`].filter(Boolean);
  return h(
    'td',
    { class: `mark-cell mark-${isFirst ? 'first' : KIND[data.status] ?? 'part'}`, title: notes.join(', ') || null },
    h('strong', {}, data.points, data.bonus && h('sup', {}, `+${data.bonus}`)),
    h('span', {}, shortTime(data.time), data.penalty && h('i', {}, ` (${data.penalty})`)),
  );
}

function table({ rows, problems }, key) {
  // Problems open from here only for those who are in the contest
  const canOpen = currentContest()?.key === key;
  const head = (problem) =>
    h('th', { class: 'mark-head' },
      canOpen
        ? h('button', { type: 'button', class: 'mark-head__name', title: `Mở ${problem.name}`, onclick: () => go('workspace', { contest: key, order: problem.order }) }, problem.name)
        : h('span', { class: 'mark-head__name' }, problem.name),
      h('small', {}, `${score(problem.points)} điểm`));
  return h(
    'table',
    { class: 'rank' },
    h('thead', {}, h('tr', {}, h('th', { class: 'rank__place' }, 'Hạng'), h('th', { class: 'rank__name' }, 'Thí sinh'),
      h('th', { class: 'rank__total' }, 'Tổng điểm'), h('th', { class: 'rank__time' }, 'Thời gian'), problems.map(head))),
    h('tbody', {}, rows.map((row) => {
      const isMe = row.username === app.username;
      return h(
        'tr',
        { class: [isMe && 'is-me', row.is_disqualified && 'is-out'].filter(Boolean).join(' ') || null },
        h('td', { class: 'rank__place' }, place(row)),
        h('td', { class: 'rank__name' },
          h('div', {}, h('strong', { class: ratingClass(row.rating), title: `@${row.username}` }, row.name),
            isMe && h('span', { class: 'tag tag-on' }, 'Bạn'), Boolean(row.virtual) && h('span', { class: 'tag' }, 'Thi ảo'), row.is_disqualified && h('span', { class: 'tag' }, 'Bị loại'))),
        h('td', { class: 'rank__total' }, score(row.points)),
        h('td', { class: 'rank__time' }, clock(row.cumulative_time, true)),
        row.problem_cells.map(cell),
      );
    })),
  );
}

/**
 * Draws the scoreboard and keeps it fresh while the contest goes on. Returns {refresh, stop}: what the button does, and
 * what to do when the page is left.
 */
export function drawRanking(target, { key, isRunning }) {
  let waiting;
  let isLeft = false;
  let board = null;

  function draw(data) {
    if (!data.rows.length) {
      fill(target, h('div', { class: 'sheet' }, empty('Chưa có ai trên bảng.')));
      return;
    }
    const across = board?.scrollLeft ?? 0;
    board = h('div', { class: 'rank-scroll', tabindex: '0' }, table(data, key));
    fill(
      target,
      h('div', { class: 'sheet' },
        h('div', { class: 'rank-top' },
          h('span', {}, h('strong', {}, `${count(data.rows.length)} lượt tham gia`), `, ${data.problems.length} bài`),
          h('span', { role: 'status' }, `Cập nhật lúc ${atClock(data.now)}`)),
        !data.full && h('p', { class: 'rank-note' }, 'Bảng xếp hạng đang được giấu nên bạn chỉ thấy dòng của mình.'),
        board),
      h('p', { class: 'rank-legend' }, data.full && h('span', {}, h('i', { class: 'mark-first' }), 'Giải đúng sớm nhất'), h('span', {}, 'Số trong ngoặc là số lần nộp sai trước đó')),
    );
    board.scrollLeft = across;
  }

  const load = () => get(`/contests/${key}/ranking`);
  function later() {
    clearTimeout(waiting);
    if (!isLeft && isRunning()) waiting = setTimeout(quietly, AGAIN);
  }
  async function quietly() {
    try {
      const data = await load();
      if (!isLeft) draw(data);
    } catch {
      // The last scoreboard stays, with the time it is from
    }
    later();
  }

  async function refresh() {
    clearTimeout(waiting);
    if (board) {
      try {
        const data = await load();
        if (!isLeft) draw(data);
      } catch (failure) {
        toast(explain(failure), 'bad');
      }
    } else await show(target, load, draw);
    later();
  }

  refresh();
  return { refresh, stop: () => { isLeft = true; clearTimeout(waiting); } };
}

/** The button that asks again, and says so for a moment. */
export function refreshButton(refresh) {
  const again = button('Làm mới', {
    onclick: async () => {
      again.disabled = true;
      try {
        await refresh();
      } finally {
        again.disabled = false;
      }
    },
  }, 'again');
  return again;
}
