import { ask, askText, button, fill, h, icon, segments, toast } from '../dom.js';
import { native } from '../native.js';
import { go } from '../router.js';
import { app, currentContest, get, post, serverNow, setCurrentContest } from '../state.js';
import { drawStatement, link } from '../statement.js';
import { atMoment, clock, count, duration, explain, limitMemory, limitTime, number } from '../words.js';
import { empty, progress, show } from './parts.js';

export default async function contest(place, { key, tab = 'problems' }) {
  let ticking;
  const load = () => show(place, () => get(`/contests/${key}`), draw);

  async function enter(data) {
    if (data.exam && !(await ask({
      title: `Vào thi “${data.name}”`,
      text: 'Bài thi này làm trên client và mở toàn màn hình. Mỗi bài chỉ tính lần nộp cuối cùng.',
      yes: 'Vào thi',
    }))) return;
    let code = null;
    if (data.needs_code) {
      code = await askText({ title: 'Mã tham gia', text: 'Người tổ chức sẽ cho bạn mã này.', label: 'Mã', yes: 'Vào thi' });
      if (code === null) return;
    }
    try {
      const { participation } = await post(`/contests/${key}/join`, { access_code: code });
      setCurrentContest(participation);
      if (participation.exam) native.fullScreen(true).catch(() => {});
      await load();
    } catch (failure) {
      toast(explain(failure), 'bad');
    }
  }

  async function exit(data) {
    const sure = await ask({
      title: `Rời “${data.name}”?`,
      text: 'Đồng hồ vẫn chạy tiếp. Còn giờ thì bạn vào lại được, bài đã nộp vẫn còn.',
      yes: 'Rời cuộc thi',
    });
    if (!sure) return;
    try {
      await post(`/contests/${key}/leave`);
      setCurrentContest(null);
      native.fullScreen(false).catch(() => {});
      await load();
    } catch (failure) {
      toast(explain(failure), 'bad');
    }
  }

  function draw(data) {
    clearInterval(ticking);
    if (data.participation) setCurrentContest(data.participation);
    else if (currentContest()?.key === key) setCurrentContest(null);

    const time = h('strong', { class: 'timer__time' });
    const caption = h('span', { class: 'timer__caption' });
    const [start, end] = [Date.parse(data.participation?.start ?? data.start), Date.parse(data.participation?.end ?? data.end)];
    const wasWaiting = serverNow() < start;
    const isOver = serverNow() > end;
    const tick = () => {
      const now = serverNow();
      if (now > end) {
        caption.textContent = 'Đã kết thúc';
        time.textContent = '';
        clearInterval(ticking);
        if (!isOver) load();
        return;
      }
      // The problems open at this moment
      if (wasWaiting && now >= start) {
        clearInterval(ticking);
        load();
        return;
      }
      caption.textContent = now < start ? 'Bắt đầu sau' : 'Còn lại';
      time.textContent = clock(((now < start ? start : end) - now) / 1000);
    };

    const body = h('div');
    const views = [['problems', 'Đề bài'], ['ranking', 'Xếp hạng'], ['about', 'Thông tin']];
    const open = (name) => {
      tab = name;
      if (name === 'ranking') drawRanking(body, data);
      else if (name === 'about') fill(body, h('div', { class: 'sheet sheet-pad' }, data.description ? drawStatement(data.description) : empty('Cuộc thi này không có lời giới thiệu.'),
        h('p', {}, link(data.url, 'Xem trên web'))));
      else drawProblems(body, data);
    };
    const canEnter = !data.participation && data.can_join && data.open && !currentContest();
    place.append(
      h(
        'header',
        { class: 'title title-contest' },
        h('div', {}, h('h1', {}, data.name), h('p', { class: 'title__note' }, `${atMoment(data.start)}, làm trong ${duration(data.time_limit ?? (Date.parse(data.end) - Date.parse(data.start)) / 1000)}`)),
        h('div', { class: 'timer' }, caption, time),
        canEnter && button(isOver ? 'Làm lại như thi thật' : 'Vào thi', { kind: 'main', onclick: () => enter(data) }),
        data.participation?.can_leave && button('Rời cuộc thi', { onclick: () => exit(data) }, 'leave'),
      ),
      segments('Phần', views, tab, open),
      body,
    );
    open(tab);
    tick();
    ticking = setInterval(tick, 500);
  }

  await load();
  return () => clearInterval(ticking);
}

function drawProblems(place, data) {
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
  fill(place, h('div', { class: 'sheet' }, h(
    'table',
    { class: 'rows' },
    h('thead', {}, h('tr', {}, h('th', { class: 'col-mark' }), h('th', {}, 'Bài'), h('th', { class: 'col-number' }, 'Giới hạn'), h('th', { class: 'col-number' }, 'Lượt nộp còn'), h('th', { class: 'col-number' }, 'Điểm'))),
    h('tbody', {}, data.problems.map((problem) => {
      const open = () => (problem.needed
        ? toast(explain({ code: 'locked', needed: problem.needed }))
        : go('workspace', { contest: data.key, order: problem.order }));
      return h(
        'tr',
        { onclick: open, class: problem.needed ? 'is-locked' : null },
        h('td', { class: 'col-mark' }, problem.needed ? icon('lock') : progress(problem)),
        h('td', {}, h('button', { type: 'button', class: 'row-link', onclick: (event) => { event.stopPropagation(); open(); } }, problem.name)),
        h('td', { class: 'col-number' }, `${limitTime(problem.time_limit)}, ${limitMemory(problem.memory_limit)}`),
        h('td', { class: 'col-number' }, problem.submissions_left === null ? 'Không giới hạn' : count(problem.submissions_left)),
        h('td', { class: 'col-number' }, h('strong', {}, problem.state === 'tried' ? `${number(problem.score)}/${number(problem.points)}` : number(problem.points))),
      );
    })),
  )));
}

function drawRanking(place, data) {
  fill(place);
  if (!data.ranking) {
    place.append(h('div', { class: 'sheet' }, empty(explain({ code: 'ranking_hidden' }))));
    return;
  }
  show(place, () => get(`/contests/${data.key}/ranking`), ({ rows, problems, full }) => {
    if (!rows.length) {
      place.append(h('div', { class: 'sheet' }, empty('Chưa có ai trên bảng.')));
      return;
    }
    place.append(
      full ? '' : h('p', { class: 'sheet__note' }, 'Bảng xếp hạng đang được giấu nên bạn chỉ thấy dòng của mình.'),
      h('div', { class: 'sheet sheet-scroll' }, h(
        'table',
        { class: 'rows rows-ranking' },
        h('thead', {}, h('tr', {}, h('th', { class: 'col-place' }, 'Hạng'), h('th', {}, 'Thành viên'), h('th', { class: 'col-number' }, 'Điểm'),
          problems.map((problem) => h('th', { class: 'col-cell' }, problem.label)))),
        h('tbody', {}, rows.map((row) => h(
          'tr',
          { class: row.username === app.username ? 'is-me' : null },
          h('td', { class: 'col-place' }, h('strong', {}, row.rank)),
          h('td', {}, row.username, row.organization && h('small', {}, row.organization)),
          h('td', { class: 'col-number' }, h('strong', {}, number(row.points))),
          row.problem_cells.map((cell) => h('td', { class: 'col-cell' }, cell.has_data && h('span', { class: `score ${cell.status}` }, cell.points))),
        ))),
      )),
    );
  });
}
