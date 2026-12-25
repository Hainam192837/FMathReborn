/** Who is using the program, how they like it, and the conversation with the website. */

import { native } from './native.js';
import { isOffline } from './words.js';

export const DEFAULTS = {
  look: 'system',
  theme: 'cobalt',
  /** True when the person picked the theme here; otherwise it is the one of the website. */
  ownTheme: false,
  statementFont: null,
  statementSize: 16,
  codeFont: null,
  fontSize: 15,
  tabSize: 4,
  options: { cpp: '-O2 -Wall', c: '-O2 -Wall' },
  /** The language last used, for the next problem. */
  language: null,
  /** Sizes of the panes, in percent. */
  left: 44,
  bottom: 42,
  /** Whether the menu is folded away beside a problem of a contest. Until it is chosen, the window decides. */
  hideMenu: null,
};

export const app = {
  version: '',
  system: 'linux',
  server: '',
  username: null,
  settings: structuredClone(DEFAULTS),
  /** What the website said at the start: the person, the languages, the topics. */
  start: null,
  offline: false,
  /** How far the clock of this computer is behind the one of the website, in milliseconds. */
  shift: 0,
};

/** Says "signed-out", "network" (after app.offline changed), "person" (after app.start changed) and "menu". */
export const bus = new EventTarget();
const say = (name) => bus.dispatchEvent(new Event(name));

export async function begin() {
  const beginning = await native.begin();
  Object.assign(app, { ...beginning, settings: { ...structuredClone(DEFAULTS), ...beginning.settings } });
}

let saving;
export function change(settings) {
  Object.assign(app.settings, settings);
  clearTimeout(saving);
  saving = setTimeout(() => native.saveSettings(app.settings).catch(() => {}), 300);
}

/** A shortcut the way the keyboard of this computer has it. */
export const shortcut = (key) => (app.system === 'macos' ? `⌘ + ${key}` : `Ctrl + ${key}`);
/** On a Mac, F9 needs a second key and often does something else. */
export const runKey = () => (app.system === 'macos' ? shortcut('R') : 'F9');

export const isMenuHidden = () => app.settings.hideMenu ?? window.innerWidth < 1200;

export function hideMenu(hideMenu) {
  change({ hideMenu });
  say('menu');
}

export const serverNow = () => Date.now() + app.shift;

function setOffline(offline) {
  if (app.offline === offline) return;
  app.offline = offline;
  say('network');
}

async function send(method, path, body) {
  try {
    const answer = await native.request(method, path, body);
    if (answer?.now) app.shift = Date.parse(answer.now) - Date.now();
    setOffline(false);
    return answer;
  } catch (failure) {
    if (isOffline(failure)) setOffline(true);
    else if (failure?.status) setOffline(false);
    if (failure?.code === 'signed_out' && app.username) {
      app.username = null;
      say('signed-out');
    }
    throw failure;
  }
}

export function get(path, query = {}) {
  const words = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value !== null && value !== undefined && value !== '') words.set(name, value);
  }
  const text = words.toString();
  return send('GET', `/client${path}${text && '?'}${text}`, null);
}

export const post = (path, body = {}) => send('POST', `/client${path}`, body);

/** Like `get`, and keeps the answer for the next time there is no network. */
export async function getKept(key, path) {
  try {
    const data = await get(path);
    native.put('pages', key, data).catch(() => {});
    return { data, old: false };
  } catch (failure) {
    const data = isOffline(failure) ? await native.take('pages', key).catch(() => null) : null;
    if (data) return { data, old: true };
    throw failure;
  }
}

export async function loadStart() {
  const { data } = await getKept('start', '/start');
  const before = currentContest();
  app.start = data;
  leaveFullScreen(before);
  if (data.theme && !app.settings.ownTheme && data.theme !== app.settings.theme) change({ theme: data.theme });
  say('person');
  return data;
}

/** The contest the person is in, or null. */
export const currentContest = () => app.start?.user?.contest ?? null;

export function setCurrentContest(participation) {
  const before = currentContest();
  if (app.start) app.start.user.contest = participation;
  leaveFullScreen(before);
  say('person');
}

/** An exam fills the screen for as long as it lasts, however it ends. */
function leaveFullScreen(before) {
  if (before?.exam && !currentContest()) native.fullScreen(false).catch(() => {});
}

const EVERYWHERE = [
  { key: 'CPP17', name: 'C++17', common_name: 'C++', extension: 'cpp', template: '' },
  { key: 'PY3', name: 'Python 3', common_name: 'Python', extension: 'py', template: '' },
  { key: 'PAS', name: 'Pascal', common_name: 'Pascal', extension: 'pas', template: '' },
  { key: 'JAVA8', name: 'Java 8', common_name: 'Java', extension: 'java', template: '' },
];

/** Every language the judges have, the common ones first. */
export function languages() {
  const order = ['CPP17', 'CPP20', 'CPP14', 'CPPTHEMIS', 'CPP11', 'CPP03', 'PY3', 'PYPY3', 'PAS', 'JAVA8', 'C11', 'C'];
  const place = (key) => (order.includes(key) ? order.indexOf(key) : order.length);
  const list = app.start?.languages?.length ? [...app.start.languages] : [...EVERYWHERE];
  return list.sort((a, b) => place(a.key) - place(b.key) || a.name.localeCompare(b.name, 'vi'));
}

export const language = (key) => languages().find((row) => row.key === key) ?? { key, name: key, common_name: '', extension: 'txt', template: '' };

/** The language to begin with, among those that may be used. */
export function favouriteLanguage(allowed = null) {
  const can = (key) => key && (allowed ? allowed.includes(key) : languages().some((row) => row.key === key));
  const wishes = [app.settings.language, app.start?.default_language, 'CPP17', 'CPP20', 'CPP14', 'PY3'];
  return wishes.find(can) ?? allowed?.[0] ?? 'CPP17';
}

// -------------------------------------------------------------------------------------------------- look

const darkSystem = window.matchMedia('(prefers-color-scheme: dark)');

export const isDark = () => app.settings.look === 'dark' || (app.settings.look === 'system' && darkSystem.matches);

export function applyLook() {
  const root = document.documentElement;
  root.dataset.theme = app.settings.theme;
  root.dataset.look = isDark() ? 'dark' : 'light';
  // An unknown theme has no colours: the website may be newer than this program
  if (!getComputedStyle(root).getPropertyValue('--bg').trim()) root.dataset.theme = DEFAULTS.theme;
  native.dark(isDark()).catch(() => {});
  say('look');
}

const quoted = (font) => font && `"${font.replaceAll(/["\\]/g, '')}"`;

/** The font for code, with what to use when it is gone from this computer. */
export const codeFonts = () => [quoted(app.settings.codeFont), '"JetBrains Mono"', 'ui-monospace', 'monospace'].filter(Boolean).join(', ');

/** The fonts that the person chose for statements and for code. The rest of the program keeps those of the theme. */
export function applyFonts() {
  const { style } = document.documentElement;
  const { statementFont, statementSize } = app.settings;
  style.setProperty('--font-code', codeFonts());
  style.setProperty('--font-statement', statementFont ? `${quoted(statementFont)}, var(--font-sans)` : 'var(--font-sans)');
  style.setProperty('--size-statement', `${statementSize}px`);
}

darkSystem.addEventListener('change', applyLook);
bus.addEventListener('person', () => {
  if (document.documentElement.dataset.theme !== app.settings.theme) applyLook();
});
