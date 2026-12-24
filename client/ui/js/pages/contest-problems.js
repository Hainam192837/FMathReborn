/** The menu's first place during a contest. It opens a problem straight away: the others are one click from there. */

import { button, fill, h } from '../dom.js';
import { native } from '../native.js';
import { go } from '../router.js';
import { app, currentContest } from '../state.js';
import { explain } from '../words.js';
import { contestTimer, loadCurrent } from './contest-parts.js';
import { empty, show } from './parts.js';

/** The problem that was open last in this run of the program: {contest, order}. */
let last = null;
export const remember = (contest, order) => { last = { contest, order: Number(order) }; };

export default async function contestProblems(place) {
  const { key } = currentContest();
  const open = (order) => go('workspace', { contest: key, order }, { replace: true });
  if (last?.contest === key) {
    await open(last.order);
    return undefined;
  }

  let timer = null;
  const load = () => show(place, loadCurrent, draw);

  async function draw(data) {
    timer?.stop();
    if (!data) return;
    const problem = await choose(data);
    if (problem) {
      await open(problem.order);
      return;
    }
    // Only before the start, or when nothing can be opened
    const { start, end } = data.participation;
    timer = contestTimer(Date.parse(start), Date.parse(end), load);
    const body = h('div', { class: 'sheet' });
    place.append(h('header', { class: 'title title-contest' }, h('div', {}, h('h1', {}, 'Đề bài'), h('p', { class: 'title__note' }, data.name)), timer.node), body);
    const [first] = data.problems ?? [];
    fill(body, empty(!data.problems ? 'Đề sẽ mở khi cuộc thi bắt đầu.' : first ? explain({ code: 'locked', needed: first.needed }) : 'Cuộc thi này chưa có bài nào.', button('Làm mới', { onclick: load }, 'again')));
  }

  await load();
  return () => timer?.stop();
}

/** Where the person left off, or else the first problem that is still to be solved. */
async function choose({ key, problems }) {
  const open = (problems ?? []).filter((problem) => !problem.needed);
  const toDo = open.filter((problem) => problem.state !== 'solved');
  const drafts = app.username ? (await native.take('drafts', 'recent').catch(() => null)) ?? [] : [];
  const draft = drafts.find(({ params }) => params?.contest === key);
  return toDo.find((problem) => problem.order === Number(draft?.params.order)) ?? toDo[0] ?? open[0] ?? null;
}
