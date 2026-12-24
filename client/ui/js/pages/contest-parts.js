/** What the pages about a contest share: its clock and its list of problems. */

import { fill, h, icon, toast } from '../dom.js';
import { go } from '../router.js';
import { currentContest, get, serverNow, setCurrentContest } from '../state.js';
import { clock, count, explain, limitMemory, limitTime, number } from '../words.js';
import { empty, progress } from './parts.js';

/** Counts down to the start and then to the end. `turn` is called when either of them comes. */
export function contestTimer(start, end, turn) {
  const time = h('strong', { class: 'timer__time' });
  const caption = h('span', { class: 'timer__caption' });
  let ticking;
  const wasWaiting = serverNow() < start;
  const wasOver = serverNow() > end;
  const tick = () => {
    const now = serverNow();
    const isOver = now > end;
    caption.textContent = isOver ? 'Đã kết thúc' : now < start ? 'Bắt đầu sau' : 'Còn lại';
    time.textContent = isOver ? '' : clock(((now < start ? start : end) - now) / 1000);
    if (isOver || (wasWaiting && now >= start)) clearInterval(ticking);
    // The clock of the website may be a moment behind
    if ((isOver && !wasOver) || (wasWaiting && now >= start)) ticking = setTimeout(turn, 1200);
  };
  ticking = setInterval(tick, 500);
  tick();
  return { node: h('div', { class: 'timer' }, caption, time), stop: () => clearTimeout(ticking) };
}

/**
 * The contest the person is in, fresh from the website. When it is over for them, this leads to its page and gives null.
 */
export async function loadCurrent() {
  const { key } = currentContest();
  const data = await get(`/contests/${key}`);
  if (data.participation) {
    setCurrentContest(data.participation);
    return data;
  }
  contestIsOver(key);
  return null;
}

export function contestIsOver(key) {
  // It may also be that the person has left it on the website
  const isTimeUp = serverNow() >= Date.parse(currentContest()?.end ?? 0);
  setCurrentContest(null);
  toast(isTimeUp ? 'Hết giờ làm bài. Đây là kết quả của cuộc thi.' : explain({ code: 'not_in_contest' }));
  go('contest', { key, tab: isTimeUp ? 'ranking' : 'problems' }, { replace: true });
}

export function drawProblems(place, data) {
  if (!data.problems) {
    const now = currentContest();
    fill(place, h('div', { class: 'sheet' }, empty(
      now && now.key !== data.key ? explain({ code: 'in_other_contest', name: now.name })
        : data.open ? 'Vào thi để xem đề.' : 'Đề sẽ mở khi cuộc thi bắt đầu.')));
    return;
  }
  if (!data.problems.length) {
    fill(place, h('div', { class: 'sheet' }, empty('Cuộc thi này chưa có bài nào.')));
    return;
  }
  const isLimited = data.problems.some((problem) => problem.max_submissions);
  fill(place, h('div', { class: 'sheet' }, h(
    'table',
    { class: 'rows' },
    h('thead', {}, h('tr', {}, h('th', { class: 'col-mark' }), h('th', {}, 'Bài'), h('th', { class: 'col-number' }, 'Thời gian'), h('th', { class: 'col-number' }, 'Bộ nhớ'),
      isLimited && h('th', { class: 'col-number' }, 'Lượt nộp còn'), h('th', { class: 'col-number' }, 'Điểm'))),
    h('tbody', {}, data.problems.map((problem) => {
      const open = () => (problem.needed
        ? toast(explain({ code: 'locked', needed: problem.needed }))
        : go('workspace', { contest: data.key, order: problem.order }));
      return h(
        'tr',
        { onclick: open, class: problem.needed ? 'is-locked' : null },
        h('td', { class: 'col-mark' }, problem.needed ? icon('lock') : progress(problem)),
        h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: (event) => { event.stopPropagation(); open(); } }, problem.name)),
        h('td', { class: 'col-number' }, limitTime(problem.time_limit)),
        h('td', { class: 'col-number' }, limitMemory(problem.memory_limit)),
        isLimited && h('td', { class: 'col-number' }, problem.submissions_left === null ? 'Không giới hạn' : count(problem.submissions_left)),
        h('td', { class: 'col-number' }, h('strong', {}, problem.state === 'tried' ? `${number(problem.score)}/${number(problem.points)}` : number(problem.points))),
      );
    })),
  )));
}
