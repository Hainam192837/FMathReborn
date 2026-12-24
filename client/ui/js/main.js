import { logo } from './brand.js';
import { button, h, icon, toast } from './dom.js';
import { native } from './native.js';
import { back, forgetTrail, go, here, onDraw, register, settle } from './router.js';
import { app, applyFonts, applyLook, begin, bus, currentContest, get, isMenuHidden, loadStart, serverNow } from './state.js';
import { clock, explain } from './words.js';

import account from './pages/account.js';
import contest from './pages/contest.js';
import { contestIsOver } from './pages/contest-parts.js';
import contests from './pages/contests.js';
import login from './pages/login.js';
import people from './pages/people.js';
import problems from './pages/problems.js';
import settings from './pages/settings.js';
import submission from './pages/submission.js';
import submissions from './pages/submissions.js';
import tools from './pages/tools.js';
import workspace from './pages/workspace.js';

for (const [name, page] of Object.entries({
  account, contest, contests, login, people, problems, settings, submission, submissions, tools, workspace,
})) register(name, page);

const root = document.getElementById('app');

/**
 * The menu is a hand: five fingers, and the one that points at the page is stretched out. During a contest the same
 * fingers point at that contest only. The third part is the word for it then.
 */
const FINGERS = [
  ['problems', 'Bài tập', ['problems'], 'Đề bài'],
  ['contests', 'Cuộc thi', ['contests', 'contest']],
  ['submissions', 'Bài nộp', ['submissions', 'submission']],
  ['people', 'Xếp hạng', ['people']],
  ['tools', 'Công cụ', ['tools']],
];
/** These take the whole window. */
const WIDE = ['login', 'workspace'];

/** At work on a problem of the contest that is going on. The menu stays beside it. */
const isWorking = (visit) => visit?.name === 'workspace' && Boolean(visit.params.contest) && visit.params.contest === currentContest()?.key;

function point(page) {
  const now = currentContest();
  if (page === 'problems' && isWorking(here())) return undefined;
  return page === 'contests' && now ? go('contest', { key: now.key }) : go(page);
}

const menu = h('nav', { class: 'hand', 'aria-label': 'Menu' });
const main = h('main', { class: 'page', tabindex: '-1' });
const shell = h('div', { class: 'shell' }, menu, main);

function foldMenu() {
  shell.classList.toggle('is-folded', isMenuHidden());
}

function drawMenu() {
  // A problem of a contest that is over belongs to that contest, not to the archive
  const name = here()?.name === 'workspace' ? (isWorking(here()) ? 'problems' : 'contest') : here()?.name;
  if (!menu.children.length) {
    menu.append(
      h('div', { class: 'hand__logo' }, logo()),
      h(
        'div',
        { class: 'hand__fingers' },
        FINGERS.map(([page, label]) =>
          h('button', { type: 'button', class: 'finger', data: { page }, onclick: () => point(page) }, h('span', {}, label), h('i', { class: 'finger__nail' })),
        ),
      ),
      h('div', { class: 'hand__contest' }),
      h('div', { class: 'hand__rest' }),
    );
  }
  for (const item of menu.querySelectorAll('.finger')) {
    const [, label, pages, during = label] = FINGERS.find(([page]) => page === item.dataset.page);
    item.firstChild.textContent = currentContest() ? during : label;
    if (pages.includes(name)) item.setAttribute('aria-current', 'page');
    else item.removeAttribute('aria-current');
  }
  drawContest();
  drawPerson();
}

let ticking;
function drawContest() {
  clearInterval(ticking);
  const place = menu.querySelector('.hand__contest');
  const now = currentContest();
  place.replaceChildren();
  if (!now || !app.username) return;
  const left = h('strong', {});
  const caption = h('span', {});
  const tick = () => {
    const [start, end] = [Date.parse(now.start), Date.parse(now.end)];
    const waiting = serverNow() < start;
    left.textContent = clock(((waiting ? start : end) - serverNow()) / 1000);
    caption.textContent = waiting ? 'Sắp bắt đầu' : 'Còn lại';
    if (serverNow() > end) {
      clearInterval(ticking);
      afterContest(now.key);
    }
  };
  ticking = setInterval(tick, 500);
  tick();
  // Beside a problem, its own bar has the name and the time
  if (isWorking(here())) return;
  place.append(
    h('button', { type: 'button', class: 'now', onclick: () => go('problems') },
      h('span', { class: 'now__name' }, now.name), h('span', { class: 'now__time' }, caption, left)),
  );
}

/** Pages that show the contest have a clock of their own, and go to the results by themselves. */
function afterContest(key) {
  if (['problems', 'people', 'contest'].includes(here()?.name)) return;
  // The clock of the website may be a moment behind
  setTimeout(() => {
    loadStart().then(() => {
      if (currentContest()) return;
      if (here()?.name === 'submissions') contestIsOver(key);
      else toast('Hết giờ làm bài. Kết quả nằm trong mục Cuộc thi.');
    }, () => {});
  }, 1500);
}

function drawPerson() {
  const place = menu.querySelector('.hand__rest');
  const at = (name) => (here()?.name === name ? 'page' : null);
  place.replaceChildren(
    ...(app.offline ? [h('p', { class: 'hand__offline' }, 'Không có mạng')] : []),
    h(
      'div',
      { class: 'rest' },
      h('button', { type: 'button', class: 'me', 'aria-current': at('account'), title: app.username && 'Tài khoản', onclick: () => go(app.username ? 'account' : 'login') },
        icon('person'), h('span', { class: 'me__name' }, app.username || 'Đăng nhập')),
      h('button', { type: 'button', class: 'me me-settings', 'aria-current': at('settings'), title: 'Cài đặt', 'aria-label': 'Cài đặt', onclick: () => go('settings') }, icon('gear')),
    ),
  );
}

onDraw((visit) => {
  document.querySelectorAll('dialog[open]').forEach((dialog) => dialog.close('no'));
  const isWork = isWorking(visit);
  if (WIDE.includes(visit.name) && !isWork) {
    clearInterval(ticking);
    const place = h('div', { class: `wide wide-${visit.name}` });
    root.replaceChildren(place);
    return place;
  }
  const place = h('div', { class: isWork ? 'work' : `page__body page-${visit.name}` });
  shell.classList.toggle('is-working', isWork);
  foldMenu();
  main.replaceChildren(place);
  main.scrollTop = 0;
  if (!shell.isConnected) root.replaceChildren(shell);
  drawMenu();
  return place;
});

const redraw = () => { if (shell.isConnected) drawMenu(); };
bus.addEventListener('network', redraw);
bus.addEventListener('person', redraw);
bus.addEventListener('menu', foldMenu);
window.addEventListener('resize', foldMenu);
bus.addEventListener('signed-out', () => {
  forgetTrail();
  toast(explain({ code: 'signed_out' }), 'bad');
  go('login');
});

window.addEventListener('fmath-close', async () => {
  try {
    await settle();
  } finally {
    native.quit();
  }
});

window.addEventListener('keydown', (event) => {
  // Keys with which a browser would throw the page away
  if (event.key === 'F5' || (event.ctrlKey && ['r', 'p', 'u'].includes(event.key.toLowerCase()))) event.preventDefault();
  if (event.altKey && event.key === 'ArrowLeft') {
    event.preventDefault();
    back();
  }
});
// The menu of the browser offers to reload or to go back, which means nothing here
window.addEventListener('contextmenu', (event) => {
  if (!event.target.closest('input, textarea, .monaco-editor, .statement, .code-block, pre')) event.preventDefault();
});
for (const name of ['dragover', 'drop']) window.addEventListener(name, (event) => event.preventDefault());

const isOlder = (one, other) => {
  const [a, b] = [one, other].map((version) => version.split('.').map(Number));
  return a.map((part, index) => part - b[index]).find((difference) => difference) < 0;
};

/** Tells about a newer version, once a start. */
async function checkVersion() {
  try {
    const { versions } = await get('/info');
    if (!isOlder(app.version, versions.latest)) return;
    const mustUpdate = isOlder(app.version, versions.oldest);
    const text = mustUpdate
      ? `Bản ${app.version} đã quá cũ. Hãy cài FMath Code ${versions.latest} rồi mở lại.`
      : `Đã có FMath Code ${versions.latest}. Bạn đang dùng bản ${app.version}.`;
    const note = h('div', { class: 'update' }, h('span', {}, text),
      versions.url && button('Tải bản mới', { kind: 'main', onclick: () => native.openLink(versions.url) }),
      !mustUpdate && button('Để sau', { kind: 'quiet', onclick: () => note.remove() }));
    document.body.prepend(note);
  } catch {
    // Not worth a message: whatever is wrong with the network shows elsewhere
  }
}

/** The fonts of the theme come before the first page. Otherwise letters with and without accents differ for a moment. */
function loadFonts() {
  const family = getComputedStyle(document.documentElement).getPropertyValue('--font-sans').split(',')[0];
  const fonts = [400, 500, 600, 700, 800].map((weight) => document.fonts.load(`${weight} 16px ${family}`, 'aĐ'));
  return Promise.race([Promise.allSettled(fonts), new Promise((resolve) => setTimeout(resolve, 1000))]);
}

try {
  await begin();
  applyLook();
  applyFonts();
  await loadFonts();
  if (app.username) {
    try {
      await loadStart();
    } catch (failure) {
      if (app.username) toast(explain(failure), 'bad');
    }
  }
  await go(app.username ? 'problems' : 'login');
  checkVersion();
} catch (error) {
  root.replaceChildren(h('div', { class: 'empty' }, h('h1', {}, 'FMath Code gặp lỗi khi mở'), h('p', {}, String(error?.message ?? error))));
}
