import { ask, askText, button, fill, h, segments, toast } from '../dom.js';
import { native } from '../native.js';
import { forgetTrail, go } from '../router.js';
import { currentContest, get, post, serverNow, setCurrentContest } from '../state.js';
import { drawStatement, link } from '../statement.js';
import { atMoment, duration, explain } from '../words.js';
import { contestIsOver, contestTimer, drawProblems } from './contest-parts.js';
import { empty, show } from './parts.js';
import { drawRanking, refreshButton } from './ranking.js';

/**
 * A contest. For those outside it: what it is about, and afterwards its problems and results. For those in it this is
 * only the page with the rules and the way out, because the menu itself leads to the rest.
 */
export default async function contest(place, { key, tab = 'problems' }) {
  let timer = null;
  let ranking = null;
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
      // Nothing from before the contest is a step back away
      forgetTrail();
      await go('problems', {}, { replace: true });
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
      forgetTrail();
      await load();
    } catch (failure) {
      toast(explain(failure), 'bad');
    }
  }

  function draw(data) {
    timer?.stop();
    const isMine = Boolean(data.participation);
    if (isMine) setCurrentContest(data.participation);
    else if (currentContest()?.key === key) {
      contestIsOver(key);
      return;
    }

    const [start, end] = [Date.parse(data.participation?.start ?? data.start), Date.parse(data.participation?.end ?? data.end)];
    const isOver = serverNow() > end;
    const canEnter = !isMine && data.can_join && data.open && !currentContest();
    const length = data.time_limit ?? (Date.parse(data.end) - Date.parse(data.start)) / 1000;
    timer = contestTimer(start, end, load);
    place.append(h(
      'header',
      { class: 'title title-contest' },
      h('div', {}, h('h1', {}, data.name), h('p', { class: 'title__note' }, `${atMoment(data.start)}, làm trong ${duration(length)}`)),
      timer.node,
      canEnter && button(isOver ? 'Làm lại như thi thật' : 'Vào thi', { kind: 'main', onclick: () => enter(data) }),
      data.participation?.can_leave && button('Rời cuộc thi', { onclick: () => exit(data) }, 'leave'),
    ));
    if (isMine) {
      place.append(about(data));
      return;
    }

    const body = h('div');
    const again = refreshButton(() => ranking?.refresh());
    const open = (name) => {
      tab = name;
      ranking?.stop();
      ranking = null;
      again.hidden = name !== 'ranking' || !data.ranking;
      place.classList.toggle('is-wide', name === 'ranking');
      if (name === 'about') fill(body, about(data));
      else if (name === 'problems') drawProblems(body, data);
      else if (data.ranking) ranking = drawRanking(body, { key, isRunning: () => serverNow() > start && serverNow() < Date.parse(data.end) });
      else fill(body, h('div', { class: 'sheet' }, empty(explain({ code: 'ranking_hidden' }))));
    };
    place.append(
      h('div', { class: 'bar' }, segments('Phần', [['problems', 'Đề bài'], ['ranking', 'Xếp hạng'], ['about', 'Thông tin']], tab, open), h('span', { class: 'bar__space' }), again),
      body,
    );
    open(tab);
  }

  await load();
  return () => {
    timer?.stop();
    ranking?.stop();
  };
}

function about(data) {
  const rules = [
    data.exam && 'Mỗi bài chỉ tính lần nộp cuối cùng.',
    data.delayed && 'Bài nộp được chấm sau khi cuộc thi kết thúc.',
    data.fastio && 'Code C++ phải có ios::sync_with_stdio(false).',
    data.forbidden_words.length > 0 && `Không được dùng: ${data.forbidden_words.join(', ')}.`,
    data.participation && !data.participation.can_leave && 'Không được rời cuộc thi giữa chừng.',
  ].filter(Boolean);
  return h('div', { class: 'sheet sheet-pad contest-about' },
    rules.length > 0 && h('div', { class: 'rules' }, h('h2', {}, 'Lưu ý khi làm bài'), h('ul', {}, rules.map((rule) => h('li', {}, rule)))),
    data.description ? drawStatement(data.description) : h('p', { class: 'title__note' }, 'Cuộc thi này không có lời giới thiệu.'),
    h('p', {}, link(data.url, 'Xem trên web')));
}
