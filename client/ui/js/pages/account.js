/** The person's own page: who they are, what they have solved, and how the rating went. */

import { ask, button, h } from '../dom.js';
import { native } from '../native.js';
import { forgetTrail, go } from '../router.js';
import { app, getKept, setCurrentContest } from '../state.js';
import { drawStatement, link } from '../statement.js';
import { count, number, onDay } from '../words.js';
import { level, ratingClass, show } from './parts.js';
import { ratingChart, signed } from './rating-chart.js';

const RANKS = { setter: 'Người ra đề', admin: 'Quản trị' };

async function logout() {
  if (!(await ask({ title: 'Đăng xuất?', text: 'Code nháp vẫn nằm trên máy này, đăng nhập lại là thấy.', yes: 'Đăng xuất' }))) return;
  await native.logout().catch(() => {});
  setCurrentContest(null);
  app.username = null;
  app.start = null;
  forgetTrail();
  go('login');
}

function face(person) {
  const letter = h('span', { class: 'face', 'aria-hidden': 'true' }, person.display_name.trim().charAt(0).toUpperCase());
  if (!person.avatar) return letter;
  const image = h('img', { class: 'face', src: person.avatar, alt: '', referrerpolicy: 'no-referrer' });
  image.addEventListener('error', () => image.replaceWith(letter));
  return image;
}

export default async function account(place) {
  let chart = null;

  function draw({ data, old }) {
    const now = data.rating ? level(data.rating) : null;
    chart = data.ratings.length ? ratingChart(data.ratings) : null;
    const address = `${app.server}/user/${encodeURIComponent(data.username)}`;
    place.append(
      old ? h('p', { class: 'ws-old' }, 'Không có mạng. Đây là số liệu đã lưu lần trước.') : '',
      h('header', { class: 'title person' },
        face(data),
        h('div', {}, h('h1', { class: ratingClass(data.rating) }, data.display_name),
          h('p', { class: 'title__note' }, `@${data.username}`, now && `, ${now[2]}`, RANKS[data.rank] && `, ${RANKS[data.rank]}`)),
        button('Đăng xuất', { onclick: logout }, 'leave')),
      h('dl', { class: 'sheet stats' }, [
        ['Bài đã giải', count(data.problem_count)],
        ['Cuộc thi đã dự', count(data.contest_count)],
        ['Tổng điểm', number(data.points)],
        ['Điểm thành tích', number(data.performance_points)],
      ].map(([name, value]) => h('div', {}, h('dt', {}, name), h('dd', {}, value)))),
      h('div', { class: 'person-parts' },
        h('section', { class: 'sheet sheet-pad' }, h('h2', {}, 'Rating'), chart ? drawRating(data.ratings, chart) : h('p', { class: 'title__note' }, 'Chưa có. Rating tính từ những cuộc thi có ghi “Tính rating”.')),
        h('section', { class: 'sheet sheet-pad about-me' },
          h('h2', {}, 'Nhóm'),
          data.organizations.length ? h('ul', {}, data.organizations.map((name) => h('li', {}, name))) : h('p', { class: 'title__note' }, 'Bạn chưa ở trong nhóm nào.'),
          h('h2', {}, 'Giới thiệu'),
          data.about.trim() ? drawStatement(data.about) : h('p', { class: 'title__note' }, 'Bạn chưa viết gì về mình.'),
          h('p', {}, link(address, 'Mở trang cá nhân trên web')))),
    );
  }

  await show(place, () => getKept('me', '/me'), draw);
  return () => chart?.stop();
}

function drawRating(ratings, chart) {
  const last = ratings[ratings.length - 1];
  const best = Math.max(...ratings.map((one) => one.rating));
  const change = ratings.length > 1 ? last.rating - ratings[ratings.length - 2].rating : null;
  const figure = (name, value, kind) => h('div', {}, h('dt', {}, name), h('dd', { class: kind }, value));
  return [
    h('dl', { class: 'figures' },
      figure('Hiện tại', count(last.rating), ratingClass(last.rating)),
      figure('Cao nhất', count(best), ratingClass(best)),
      change !== null && figure('Thay đổi gần nhất', signed(change), change < 0 ? 'ink-wrong' : 'ink-right')),
    chart.node,
    h('details', { class: 'history' }, h('summary', {}, `Từng cuộc thi (${ratings.length})`),
      h('table', { class: 'rows' },
        h('thead', {}, h('tr', {}, h('th', {}, 'Cuộc thi'), h('th', { class: 'col-number' }, 'Hạng'), h('th', { class: 'col-number' }, 'Rating'), h('th', { class: 'col-number' }, 'Thay đổi'))),
        h('tbody', {}, ratings.map((one, index) => h('tr', {},
          h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: () => go('contest', { key: one.key, tab: 'ranking' }) }, one.name), h('small', {}, onDay(one.date))),
          h('td', { class: 'col-number' }, count(one.rank)),
          h('td', { class: 'col-number' }, h('strong', { class: ratingClass(one.rating) }, count(one.rating))),
          h('td', { class: 'col-number' }, index ? signed(one.rating - ratings[index - 1].rating) : ''))).reverse()))),
  ];
}
