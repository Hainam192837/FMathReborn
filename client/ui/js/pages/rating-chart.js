/** How the rating went from contest to contest: one line in the colours of the levels, with the details on hover. */

import { h, svg } from '../dom.js';
import { count, inMonth, onDay } from '../words.js';
import { level, LEVELS } from './parts.js';

const HEIGHT = 300;
const EDGE = { top: 16, right: 18, bottom: 34, left: 52 };
const DAY = 86400000;

/** Round numbers from below the lowest to above the highest value, about five of them. */
function scale(low, high) {
  const step = [50, 100, 200, 250, 500, 1000].find((size) => (high - low) / size <= 5) ?? 1000;
  const from = Math.floor((low - step * 0.2) / step) * step;
  const to = Math.ceil((high + step * 0.2) / step) * step;
  return Array.from({ length: (to - from) / step + 1 }, (_, index) => from + index * step);
}

/** The first days of some months between two moments, not closer to each other than `gap` milliseconds. */
function months(from, to, gap) {
  const found = [];
  const day = new Date(from);
  day.setDate(1);
  day.setHours(0, 0, 0, 0);
  for (day.setMonth(day.getMonth() + 1); day <= to; day.setMonth(day.getMonth() + 1)) {
    if (!found.length || day - found[found.length - 1] >= gap) found.push(Number(day));
  }
  return found;
}

export function ratingChart(ratings) {
  const points = ratings.map((one, index) => ({ ...one, at: Date.parse(one.date), change: index ? one.rating - ratings[index - 1].rating : null }));
  const place = h('div', { class: 'chart' });
  const tip = h('div', { class: 'chart__tip', hidden: true });
  const values = points.map((point) => point.rating);
  const ticks = scale(Math.min(...values), Math.max(...values));
  const [bottom, top] = [ticks[0], ticks[ticks.length - 1]];
  let [from, to] = [points[0].at, points[points.length - 1].at];
  if (to - from < 14 * DAY) [from, to] = [from - 7 * DAY, to + 7 * DAY];

  function draw() {
    const width = place.clientWidth;
    if (!width) return;
    const x = (at) => EDGE.left + ((at - from) / (to - from)) * (width - EDGE.left - EDGE.right);
    const y = (value) => HEIGHT - EDGE.bottom - ((value - bottom) / (top - bottom)) * (HEIGHT - EDGE.top - EDGE.bottom);

    // From the bottom up: the colour changes where one level ends and the next begins
    const stops = LEVELS.flatMap(([limit, name], index) => {
      const share = (value) => Math.min(1, Math.max(0, (value - bottom) / (top - bottom)));
      return [index ? LEVELS[index - 1][0] : bottom, limit].map((value) => svg('stop', { offset: share(value), class: `rate-${name}` }));
    });
    const line = points.map((point, index) => `${index ? 'L' : 'M'}${x(point.at).toFixed(1)} ${y(point.rating).toFixed(1)}`).join('');
    const guide = svg('line', { class: 'chart__guide', y1: EDGE.top, y2: HEIGHT - EDGE.bottom, visibility: 'hidden' });
    const mark = svg('circle', { r: 6, class: 'chart__mark', visibility: 'hidden' });
    const everyMonth = ((to - from) / (width - EDGE.left - EDGE.right)) * 84;
    const picture = svg(
      'svg',
      { width, height: HEIGHT, role: 'img', 'aria-label': `Biểu đồ rating qua ${points.length} cuộc thi, từ ${values[0]} đến ${values[values.length - 1]}` },
      svg('defs', {}, svg('linearGradient', { id: 'levels', gradientUnits: 'userSpaceOnUse', x1: 0, x2: 0, y1: y(bottom), y2: y(top) }, stops)),
      ticks.map((value) => [
        svg('line', { class: 'chart__grid', x1: EDGE.left, x2: width - EDGE.right, y1: y(value), y2: y(value) }),
        svg('text', { class: 'chart__label', x: EDGE.left - 10, y: y(value) + 4, 'text-anchor': 'end' }, count(value)),
      ]),
      months(from, to, everyMonth).map((at) => svg('text', { class: 'chart__label', x: x(at), y: HEIGHT - 10, 'text-anchor': 'middle' }, inMonth(at))),
      guide,
      points.length > 1 && svg('path', { d: line, class: 'chart__line', stroke: 'url(#levels)' }),
      points.length <= 60 && points.map((point) => svg('circle', { cx: x(point.at), cy: y(point.rating), r: 4, class: `chart__point rate-${level(point.rating)[1]}` })),
      mark,
    );

    const show = (event) => {
      const at = event.clientX - picture.getBoundingClientRect().left;
      const point = points.reduce((best, one) => (Math.abs(x(one.at) - at) < Math.abs(x(best.at) - at) ? one : best));
      const [, name, title] = level(point.rating);
      const [left, height] = [x(point.at), y(point.rating)];
      for (const [key, value] of Object.entries({ x1: left, x2: left, visibility: 'visible' })) guide.setAttribute(key, value);
      for (const [key, value] of Object.entries({ cx: left, cy: height, visibility: 'visible', class: `chart__mark rate-${name}` })) mark.setAttribute(key, value);
      tip.replaceChildren(
        h('strong', {}, count(point.rating), point.change !== null && h('span', { class: point.change < 0 ? 'ink-wrong' : 'ink-right' }, ` ${signed(point.change)}`)),
        h('span', {}, `${title}, hạng ${count(point.rank)}`),
        h('span', {}, point.name),
        h('span', {}, onDay(point.date)),
      );
      tip.hidden = false;
      const isRight = left > width / 2;
      tip.style.left = isRight ? '' : `${left + 14}px`;
      tip.style.right = isRight ? `${width - left + 14}px` : '';
      tip.style.top = `${Math.min(Math.max(height - 40, 4), HEIGHT - 116)}px`;
    };
    const hide = () => {
      tip.hidden = true;
      guide.setAttribute('visibility', 'hidden');
      mark.setAttribute('visibility', 'hidden');
    };
    picture.addEventListener('pointermove', show);
    picture.addEventListener('pointerleave', hide);
    place.replaceChildren(picture, tip);
  }

  const size = new ResizeObserver(draw);
  size.observe(place);
  return { node: place, stop: () => size.disconnect() };
}

export const signed = (change) => (change > 0 ? `+${count(change)}` : change < 0 ? `−${count(-change)}` : '0');
