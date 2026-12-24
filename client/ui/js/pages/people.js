import { h } from '../dom.js';
import { app, currentContest, get } from '../state.js';
import { link } from '../statement.js';
import { count, number } from '../words.js';
import contestRanking from './contest-ranking.js';
import { empty, pager, ratingClass, search, show, title } from './parts.js';

const wanted = { search: '', page: 1 };

/** Everybody on the website, or everybody in the contest while the person is in one. */
export default (place) => (currentContest() ? contestRanking(place) : people(place));

async function people(place) {
  const list = h('div', { class: 'sheet' });
  const paging = h('div');
  const load = () => show(list, () => get('/people', wanted), draw);

  function draw(data) {
    paging.replaceChildren(...[pager(data.page, data.pages, (page) => { wanted.page = page; load(); })].filter(Boolean));
    if (!data.items.length) {
      list.append(empty('Không có thành viên nào khớp.'));
      return;
    }
    list.append(h(
      'table',
      { class: 'rows' },
      h('thead', {}, h('tr', {}, h('th', { class: 'col-place' }, 'Hạng'), h('th', {}, 'Thành viên'), h('th', { class: 'col-number' }, 'Rating'), h('th', { class: 'col-number' }, 'Bài đã giải'), h('th', { class: 'col-number' }, 'Điểm'))),
      h('tbody', {}, data.items.map((person) => h(
        'tr',
        { class: person.username === data.me ? 'is-me' : null },
        h('td', { class: 'col-place' }, h('strong', {}, count(person.place))),
        h('td', {}, link(`${app.server}/user/${encodeURIComponent(person.username)}`, h('strong', { class: ratingClass(person.rating) }, person.username)),
          person.organization && h('small', {}, person.organization.name)),
        h('td', { class: 'col-number' }, person.rating ? h('span', { class: ratingClass(person.rating) }, count(person.rating)) : 'Chưa có'),
        h('td', { class: 'col-number' }, count(person.problem_count)),
        h('td', { class: 'col-number' }, h('strong', {}, number(person.performance_points))),
      ))),
    ));
  }

  place.append(title('Xếp hạng', search('Tên thành viên', wanted.search, (text) => { Object.assign(wanted, { search: text, page: 1 }); load(); })), list, paging);
  await load();
}
