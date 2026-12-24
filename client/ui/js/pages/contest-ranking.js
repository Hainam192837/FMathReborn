/** The scoreboard in the menu during a contest. */

import { fill, h } from '../dom.js';
import { serverNow } from '../state.js';
import { explain } from '../words.js';
import { contestTimer, loadCurrent } from './contest-parts.js';
import { empty, show } from './parts.js';
import { drawRanking, refreshButton } from './ranking.js';

export default async function contestRanking(place) {
  let timer = null;
  let ranking = null;
  place.classList.add('is-wide');
  const load = () => show(place, loadCurrent, draw);

  function draw(data) {
    timer?.stop();
    ranking?.stop();
    if (!data) return;
    const [start, end] = [Date.parse(data.participation.start), Date.parse(data.participation.end)];
    timer = contestTimer(start, end, load);
    const body = h('div');
    place.append(
      h('header', { class: 'title title-contest' },
        h('div', {}, h('h1', {}, 'Bảng xếp hạng'), h('p', { class: 'title__note' }, data.name)),
        timer.node, data.ranking && refreshButton(() => ranking.refresh())),
      body,
    );
    if (data.ranking) ranking = drawRanking(body, { key: data.key, isRunning: () => serverNow() > start });
    else fill(body, h('div', { class: 'sheet' }, empty(explain({ code: 'ranking_hidden' }))));
  }

  await load();
  return () => {
    timer?.stop();
    ranking?.stop();
  };
}
