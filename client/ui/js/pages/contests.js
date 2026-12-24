import { h } from '../dom.js';
import { go } from '../router.js';
import { get, serverNow } from '../state.js';
import { atMoment, count, duration, onDay, until } from '../words.js';
import { empty, pager, search, show, title } from './parts.js';

const wanted = { search: '', page: 1 };

export default async function contests(place) {
  const body = h('div');
  const load = () => show(body, () => get('/contests', wanted), draw);

  function draw({ present, past }) {
    const running = present.filter((contest) => Date.parse(contest.start) <= serverNow());
    const coming = present.filter((contest) => Date.parse(contest.start) > serverNow());
    const parts = [
      group('Đang diễn ra', running, (contest) => `Còn ${until(contest.end, serverNow())}`),
      group('Sắp tới', coming, (contest) => `Bắt đầu sau ${until(contest.start, serverNow())}`),
      group('Đã kết thúc', past.items, (contest) => onDay(contest.end)),
    ].filter(Boolean);
    if (parts.length) body.append(...parts);
    else body.append(empty(wanted.search ? 'Không có cuộc thi nào khớp.' : 'Chưa có cuộc thi nào.'));
    const paging = pager(past.page, past.pages, (page) => { wanted.page = page; load(); });
    if (paging) body.append(paging);
  }

  place.append(title('Cuộc thi', search('Tên cuộc thi', wanted.search, (text) => { Object.assign(wanted, { search: text, page: 1 }); load(); })), body);
  await load();
}

function group(name, items, when) {
  if (!items.length) return null;
  return h('section', { class: 'group' }, h('h2', {}, name), h('div', { class: 'sheet' }, h('table', { class: 'rows' }, h('tbody', {}, items.map((contest) => {
    const open = () => go('contest', { key: contest.key });
    const length = contest.time_limit ?? (Date.parse(contest.end) - Date.parse(contest.start)) / 1000;
    const notes = [contest.exam && 'Thi trên client', contest.rated && 'Tính rating', contest.needs_code && 'Cần mã tham gia'].filter(Boolean);
    return h(
      'tr',
      { onclick: open },
      h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: (event) => { event.stopPropagation(); open(); } }, contest.name),
        h('small', {}, `${atMoment(contest.start)}, làm trong ${duration(length)}`)),
      h('td', { class: 'col-tags' }, contest.joined && h('span', { class: 'tag tag-on' }, 'Đã tham gia'), notes.map((note) => h('span', { class: 'tag' }, note))),
      h('td', { class: 'col-number' }, `${count(contest.user_count)} người`),
      h('td', { class: 'col-when' }, h('strong', {}, when(contest))),
    );
  })))));
}
