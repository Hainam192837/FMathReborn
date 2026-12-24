/** Pieces that several pages share. */

import { button, h, icon } from '../dom.js';
import { go } from '../router.js';
import { explain } from '../words.js';

/** Fills the place with what `load` returns, or with the reason why not and a button to try again. */
export async function show(place, load, draw) {
  const waiting = setTimeout(() => place.replaceChildren(h('div', { class: 'loading', role: 'status' }, 'Đang tải…')), 250);
  try {
    const data = await load();
    clearTimeout(waiting);
    place.replaceChildren();
    await draw(data);
  } catch (failure) {
    clearTimeout(waiting);
    if (failure instanceof Error) console.error(failure);
    if (failure?.code === 'signed_out') {
      place.replaceChildren(empty('Đăng nhập để dùng phần này.', button('Đăng nhập', { kind: 'main', onclick: () => go('login') })));
      return;
    }
    place.replaceChildren(trouble(failure, () => show(place, load, draw)));
  }
}

export const trouble = (failure, again) =>
  h('div', { class: 'empty' }, h('p', {}, explain(failure)), again && button('Thử lại', { onclick: again }, 'again'));

export const empty = (text, ...more) => h('div', { class: 'empty' }, h('p', {}, text), ...more);

export const title = (text, ...more) => h('header', { class: 'title' }, h('h1', {}, text), ...more);

/** Previous and next, when there is more than one page. */
export function pager(page, pages, open) {
  if (pages <= 1) return null;
  const step = (label, to, name) =>
    h('button', { type: 'button', class: 'icon-btn', title: label, 'aria-label': label, disabled: to < 1 || to > pages, onclick: () => open(to) }, icon(name));
  return h('nav', { class: 'pager', 'aria-label': 'Trang' }, step('Trang trước', page - 1, 'back'), h('span', {}, `Trang ${page}/${pages}`), step('Trang sau', page + 1, 'next'));
}

export const search = (label, value, change) => {
  let waiting;
  const field = h('input', {
    type: 'search', placeholder: label, 'aria-label': label, value, spellcheck: 'false', autocomplete: 'off',
    oninput: () => { clearTimeout(waiting); waiting = setTimeout(() => change(field.value), 250); },
  });
  return h('span', { class: 'search' }, icon('search'), field);
};

/** Solved, half done or untouched. The mark has a shape of its own, not only a colour. */
export function progress(row) {
  if (row.state === 'solved') return h('span', { class: 'mark mark-solved', title: 'Đã giải' }, icon('check', 16));
  if (row.state === 'tried') return h('span', { class: 'mark mark-tried', title: 'Đang làm dở' });
  return h('span', { class: 'mark', title: 'Chưa làm' });
}

/** Up to which rating, the class with the colour, and the name. As in judge/ratings.py of the website. */
export const LEVELS = [
  [1000, 'newbie', 'Newbie'],
  [1300, 'amateur', 'Amateur'],
  [1600, 'expert', 'Expert'],
  [1900, 'candidate', 'Candidate Master'],
  [2400, 'master', 'Master'],
  [3000, 'grandmaster', 'Grandmaster'],
  [Infinity, 'target', 'Target'],
];
export const level = (rating) => LEVELS.find(([limit]) => rating < limit);
export const ratingClass = (rating) => (rating ? `rate-${level(rating)[1]}` : 'rate-none');
