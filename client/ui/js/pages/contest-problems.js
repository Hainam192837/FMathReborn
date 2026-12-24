/** The menu's first page during a contest: the problems of that contest, and nothing else. */

import { button, h } from '../dom.js';
import { native } from '../native.js';
import { go } from '../router.js';
import { app, currentContest } from '../state.js';
import { contestTimer, drawProblems, loadCurrent } from './contest-parts.js';
import { show } from './parts.js';

export default async function contestProblems(place) {
  let timer = null;
  const load = () => show(place, loadCurrent, draw);

  async function draw(data) {
    timer?.stop();
    if (!data) return;
    const { start, end } = data.participation;
    timer = contestTimer(Date.parse(start), Date.parse(end), load);
    const last = await lastOpened(data);
    const solved = data.problems?.filter((problem) => problem.state === 'solved').length ?? 0;
    const list = h('div');
    place.append(
      h('header', { class: 'title title-contest' },
        h('div', {}, h('h1', {}, 'Đề bài'), h('p', { class: 'title__note' }, data.problems ? `${data.name}. Đã giải ${solved} trên ${data.problems.length} bài.` : data.name)),
        timer.node,
        last && button(`Làm tiếp ${last.name}`, { kind: 'main', onclick: () => go('workspace', { contest: data.key, order: last.order }) })),
      list,
    );
    drawProblems(list, data);
  }

  await load();
  return () => timer?.stop();
}

/** The problem of this contest that was worked on last, if it is not solved yet. */
async function lastOpened(data) {
  const { key } = currentContest() ?? {};
  const drafts = app.username ? (await native.take('drafts', 'recent').catch(() => null)) ?? [] : [];
  const draft = drafts.find(({ params }) => params?.contest === key);
  return data.problems?.find((problem) => problem.order === Number(draft?.params.order) && problem.state !== 'solved' && !problem.needed) ?? null;
}
