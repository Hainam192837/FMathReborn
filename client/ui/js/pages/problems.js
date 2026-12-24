import { button, h, icon, segments, select } from '../dom.js';
import { native } from '../native.js';
import { go } from '../router.js';
import { app, currentContest, get } from '../state.js';
import { count, isOffline, number, percent, since } from '../words.js';
import contestProblems from './contest-problems.js';
import { empty, pager, progress, search, show, title } from './parts.js';

/** What was chosen last, for coming back from a problem. */
const wanted = { search: '', type: '', state: '', sort: 'code', page: 1 };

const COLUMNS = [
  ['Bài tập', 'name', ''],
  ['Chủ đề', null, 'col-topic'],
  ['Điểm', 'points', 'col-number'],
  ['Tỉ lệ AC', '-ac_rate', 'col-number'],
  ['Số người giải', '-user_count', 'col-number'],
];

/** During a contest the archive is closed, and this place in the menu holds the problems of the contest. */
export default (place) => (currentContest() ? contestProblems(place) : archive(place));

async function archive(place) {
  const list = h('div', { class: 'sheet' });
  const total = h('span', { class: 'bar__total' });
  const paging = h('div');
  const recent = h('div');

  const load = () => {
    recent.hidden = Boolean(wanted.search || wanted.type || wanted.state);
    return show(
      list,
      async () => {
        try {
          return await get('/problems', wanted);
        } catch (failure) {
          if (isOffline(failure)) return { kept: await keptProblems() };
          throw failure;
        }
      },
      draw,
    );
  };
  const choose = (choice) => {
    Object.assign(wanted, { page: 1 }, choice);
    return load();
  };

  function draw(data) {
    if (data.kept) return drawKept(data.kept);
    total.textContent = `${count(data.count)} bài`;
    paging.replaceChildren(...[pager(data.page, data.pages, (page) => { choose({ page }); place.parentElement.scrollTop = 0; })].filter(Boolean));
    if (!data.items.length) {
      list.append(empty('Không có bài nào khớp.', button('Bỏ lọc', { onclick: reset })));
      return undefined;
    }
    list.append(
      h(
        'table',
        { class: 'rows' },
        h('thead', {}, h('tr', {}, h('th', { class: 'col-mark' }), COLUMNS.map(header))),
        h('tbody', {}, data.items.map(row)),
      ),
    );
    return undefined;
  }

  function header([label, sort, kind]) {
    if (!sort) return h('th', { class: kind }, label);
    const isOn = wanted.sort === sort;
    return h('th', { class: kind, 'aria-sort': isOn ? 'other' : null },
      h('button', { type: 'button', class: 'sort', onclick: () => choose({ sort: isOn ? 'code' : sort }) }, label, isOn && icon('down', 14)));
  }

  const row = (problem) => {
    const open = () => go('workspace', { problem: problem.code });
    return h(
      'tr',
      { onclick: open },
      h('td', { class: 'col-mark' }, progress(problem)),
      h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: (event) => { event.stopPropagation(); open(); } }, problem.name), h('small', {}, problem.code)),
      h('td', { class: 'col-topic' }, problem.types.join(', ')),
      h('td', { class: 'col-number' }, h('strong', {}, number(problem.points))),
      h('td', { class: 'col-number' }, percent(problem.ac_rate)),
      h('td', { class: 'col-number' }, count(problem.user_count)),
    );
  };

  function drawKept(kept) {
    total.textContent = '';
    paging.replaceChildren();
    if (!kept.length) {
      list.append(empty('Không có mạng, và máy này chưa mở bài nào để đọc lại.', button('Thử lại', { onclick: load }, 'again')));
      return;
    }
    list.append(
      h('p', { class: 'sheet__note' }, 'Không có mạng. Đây là những bài bạn đã mở trên máy này.', button('Thử lại', { kind: 'quiet', onclick: load }, 'again')),
      h('table', { class: 'rows' }, h('tbody', {}, kept.map(({ code, name, points }) =>
        h('tr', { onclick: () => go('workspace', { problem: code }) },
          h('td', {}, h('button', { type: 'button', class: 'row-link' }, name), h('small', {}, code)),
          h('td', { class: 'col-number' }, h('strong', {}, number(points))))))),
    );
  }

  function reset() {
    Object.assign(wanted, { search: '', type: '', state: '', page: 1 });
    go('problems', {}, { replace: true });
  }

  const types = (app.start?.types ?? []).map(({ id, name, count: size }) => [String(id), `${name} (${size})`]);
  place.append(
    title('Bài tập', search('Tên hoặc mã bài', wanted.search, (text) => choose({ search: text }))),
    recent,
    h(
      'div',
      { class: 'bar' },
      segments('Tiến độ', [['', 'Tất cả'], ['new', 'Chưa làm'], ['tried', 'Làm dở'], ['solved', 'Đã giải']], wanted.state, (state) => choose({ state })),
      select('Chủ đề', [['', 'Mọi chủ đề'], ...types], wanted.type, (type) => choose({ type })),
      total,
    ),
    list,
    paging,
  );
  drawRecent(recent);
  await load();
}

async function keptProblems() {
  const entries = (await native.list('pages')).filter(({ key }) => key.startsWith('p:')).slice(0, 100);
  const pages = await Promise.all(entries.map(({ key }) => native.take('pages', key)));
  return pages.filter(Boolean);
}

/** The drafts touched last, to go on with. */
async function drawRecent(place) {
  const drafts = (await native.take('drafts', 'recent')) ?? [];
  if (!drafts.length) return;
  place.append(
    h('section', { class: 'recent' }, h('h2', {}, 'Làm tiếp'), h('div', { class: 'recent__row' }, drafts.slice(0, 4).map((draft) =>
      h('button', { type: 'button', class: 'recent__item', onclick: () => go('workspace', draft.params) }, h('strong', {}, draft.title), h('span', {}, `Sửa ${since(draft.at)}`))))),
  );
}
