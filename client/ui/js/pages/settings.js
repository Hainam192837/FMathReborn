import { button, copyText, fill, h, icon, segments, select, toast } from '../dom.js';
import { native } from '../native.js';
import { app, applyFonts, applyLook, bus, change, DEFAULTS, languages } from '../state.js';
import { drawStatement, link } from '../statement.js';
import { howToInstall, TOOL_NAMES } from '../words.js';
import { title } from './parts.js';

const THEMES = [['', 'Theo website'], ['cobalt', 'Xanh điện'], ['mono', 'Đơn sắc'], ['glass', 'Kính mờ'], ['pop', 'Khối màu'], ['finish', 'Về đích']];
const STATEMENT = '<p>Cho dãy số nguyên <span class="arithmatex">\\(a_1, a_2, \\ldots, a_n\\)</span>. Hãy tìm đoạn con có tổng lớn nhất.</p>';
const CODE = 'int best = a[0], sum = 0;\nfor (int x : a) {\n    sum = max(sum + x, x);  // 0O 1lI\n    best = max(best, sum);\n}';

const line = (label, control, note = null) =>
  h('div', { class: 'setting' }, h('div', {}, h('strong', {}, label), note && h('small', {}, note)), control);

const section = (id, name, note, ...parts) =>
  h('section', { class: 'group', id }, h('div', { class: 'heading' }, h('h2', {}, name)), note && h('p', { class: 'group__note' }, note), ...parts);

export default async function settings(place) {
  const sections = [
    ['general', 'Chung', general()],
    ['fonts', 'Font và cỡ chữ', fonts()],
    ['compilers', 'Trình biên dịch', compilers()],
  ];
  const contents = h('nav', { class: 'contents', 'aria-label': 'Các phần của trang' }, sections.map(([id, name, part]) =>
    h('button', { type: 'button', data: { to: id }, onclick: () => part.scrollIntoView({ block: 'start', behavior: 'smooth' }) }, name)));
  place.append(
    title('Cài đặt'),
    h('div', { class: 'settings' },
      h('div', {}, sections.map(([, , part]) => part),
        h('p', { class: 'about' }, `FMath Code ${app.version}. Dùng trình soạn code Monaco (Microsoft, giấy phép MIT) và KaTeX (Khan Academy, giấy phép MIT). `,
          link('https://github.com/Hainam192837/FMathReborn', 'Mã nguồn trên GitHub'))),
      contents),
  );

  // Marks the part that is being read: the last one whose top has passed the upper third of the window
  const page = place.parentElement;
  const follow = () => {
    const isAtEnd = page.scrollTop + page.clientHeight >= page.scrollHeight - 4;
    const passed = sections.filter(([, , part]) => part.getBoundingClientRect().top < page.clientHeight / 3);
    const [id] = (isAtEnd ? sections : passed.length ? passed : sections.slice(0, 1)).at(-1);
    for (const item of contents.children) item.toggleAttribute('aria-current', item.dataset.to === id);
  };
  page.addEventListener('scroll', follow, { passive: true });
  follow();
  return () => page.removeEventListener('scroll', follow);
}

// ---------------------------------------------------------------------------------------------------------- general

function general() {
  const setTheme = (slug) => {
    change({ ownTheme: Boolean(slug), theme: slug || app.start?.theme || app.settings.theme });
    applyLook();
  };
  const language = app.settings.language ?? app.start?.default_language ?? 'CPP17';
  return section('general', 'Chung', null, h('div', { class: 'sheet' },
    line('Sáng hay tối', segments('Sáng hay tối', [['system', 'Theo máy'], ['light', 'Sáng'], ['dark', 'Tối']], app.settings.look, (look) => { change({ look }); applyLook(); })),
    line('Bộ màu', select('Bộ màu', THEMES, app.settings.ownTheme ? app.settings.theme : '', setTheme)),
    line('Ngôn ngữ mặc định', select('Ngôn ngữ mặc định', languages().map(({ key, name }) => [key, name]), language, (picked) => change({ language: picked })),
      'Dùng cho bài chưa có code nháp, nếu đề cho phép.')));
}

// ------------------------------------------------------------------------------------------------------------ fonts

const sizes = (from, to) => Array.from({ length: to - from + 1 }, (_, index) => [from + index, `${from + index} px`]);

function fonts() {
  const statement = h('div', { class: 'sheet' });
  const code = h('div', { class: 'sheet' });
  let known = [];

  const update = (changes) => {
    change(changes);
    applyFonts();
    bus.dispatchEvent(new Event('editor'));
  };
  /** A font that was chosen and then removed from the computer stays in the list, or the list would show another. */
  const choices = (own, fits, chosen) => {
    const names = known.filter(fits).map((font) => font.name);
    if (chosen && !names.includes(chosen)) names.unshift(chosen);
    return [['', `${own} (mặc định)`], ...names.map((name) => [name, name])];
  };

  function draw() {
    const { statementFont, statementSize, codeFont, fontSize, tabSize } = app.settings;
    const own = getComputedStyle(document.documentElement).getPropertyValue('--font-sans').split(',')[0].replaceAll(/["']/g, '').replace(/ Variable$/, '');
    fill(statement,
      line('Font đề bài', select('Font đề bài', choices(own, (font) => font.vietnamese, statementFont), statementFont ?? '', (name) => { update({ statementFont: name || null }); draw(); })),
      line('Cỡ chữ đề bài', select('Cỡ chữ đề bài', sizes(12, 28), statementSize, (size) => { update({ statementSize: Number(size) }); draw(); })),
      h('div', { class: 'sample' }, drawStatement(STATEMENT), reset(statementFont || statementSize !== DEFAULTS.statementSize, { statementFont: null, statementSize: DEFAULTS.statementSize })));
    fill(code,
      line('Font code', select('Font code', choices('JetBrains Mono', (font) => font.fixed, codeFont), codeFont ?? '', (name) => { update({ codeFont: name || null }); draw(); })),
      line('Cỡ chữ code', select('Cỡ chữ code', sizes(10, 28), fontSize, (size) => { update({ fontSize: Number(size) }); draw(); })),
      line('Độ rộng tab', select('Độ rộng tab', [2, 4, 8].map((size) => [size, `${size} dấu cách`]), tabSize, (size) => update({ tabSize: Number(size) }))),
      h('div', { class: 'sample' }, h('pre', { style: { 'font-size': `${fontSize}px` } }, CODE), reset(codeFont || fontSize !== DEFAULTS.fontSize, { codeFont: null, fontSize: DEFAULTS.fontSize })));
  }
  const reset = (isChanged, values) => button('Về mặc định', { disabled: !isChanged, onclick: () => { update(values); draw(); } }, 'undo');

  async function read(isAsked) {
    try {
      known = await native.listFonts();
      draw();
      if (isAsked) toast(`Tìm thấy ${known.length} font trên máy.`);
    } catch (error) {
      if (isAsked) toast(`Không đọc được font: ${error}`, 'bad');
    }
  }

  draw();
  read(false);
  const part = section('fonts', 'Font và cỡ chữ', 'Mới cài thêm font thì bấm Đọc lại font.', statement, code);
  part.querySelector('.heading').append(button('Đọc lại font', { onclick: () => read(true) }, 'again'));
  return part;
}

// -------------------------------------------------------------------------------------------------------- compilers

/** Checking runs a compiler several times, so what it said is remembered while the program is open. */
const checked = new Map();

async function check(kind, path, isAsked) {
  const key = `${kind} ${path}`;
  if (isAsked || !checked.has(key)) checked.set(key, await native.checkTool(kind, path));
  return checked.get(key);
}

function compilers() {
  const place = h('div', { class: 'tools' }, h('div', { class: 'sheet loading' }, 'Đang tìm trình biên dịch…'));

  async function draw(again = false) {
    const found = new Map((await native.findTools(again)).map((tool) => [tool.kind, tool]));
    const card = (kind) => toolCard(kind, found.get(kind), () => draw());
    const others = Object.keys(TOOL_NAMES).filter((kind) => !['cpp', 'python'].includes(kind));
    const wasOpen = place.querySelector('details')?.open ?? false;
    fill(place, card('cpp'), card('python'),
      h('details', { class: 'others', open: wasOpen }, h('summary', {}, `Ngôn ngữ khác (${others.map((kind) => TOOL_NAMES[kind]).join(', ')})`), others.map(card)));
  }

  draw();
  const part = section('compilers', 'Trình biên dịch', 'Chỉ cần khi chạy thử trên máy này. Nộp bài thì máy chấm của FMath tự biên dịch.', place);
  part.querySelector('.heading').append(button('Tìm lại', { onclick: () => { checked.clear(); draw(true); } }, 'again'));
  return part;
}

function toolCard(kind, tool, redraw) {
  const state = h('div', { class: 'tool-card__state' });
  const field = h('input', { class: 'mono', value: tool?.path ?? '', spellcheck: 'false', autocomplete: 'off', 'aria-label': `Đường dẫn ${TOOL_NAMES[kind]}`, placeholder: app.system === 'windows' ? 'C:\\…' : '/usr/bin/…', oninput: () => { tried = null; draw(); } });
  let tried = null;
  let isBusy = false;

  const isNew = () => field.value.trim() && field.value.trim() !== tool?.path;
  const use = button('Áp dụng', { kind: 'main', onclick: () => apply(field.value.trim()) });
  const test = button('Kiểm tra', { onclick: () => run(true) }, 'check');

  async function run(isAsked) {
    const path = field.value.trim();
    if (!path || isBusy) return;
    isBusy = true;
    draw();
    try {
      const result = await check(kind, path, isAsked);
      if (field.value.trim() === path) {
        // The folder of a compiler will do too
        if (result.path) field.value = result.path;
        tried = result;
      }
    } catch (error) {
      toast(String(error), 'bad');
    }
    isBusy = false;
    draw();
  }

  async function apply(path) {
    try {
      await native.setTool(kind, path);
      toast(path ? `Đã đổi trình biên dịch ${TOOL_NAMES[kind]}.` : `${TOOL_NAMES[kind]} dùng lại bản tự tìm.`);
      await redraw();
    } catch (error) {
      toast(String(error), 'bad');
    }
  }

  async function browse() {
    const path = await native.pickTool().catch((error) => { toast(String(error), 'bad'); });
    if (!path) return;
    field.value = path;
    tried = null;
    await run(true);
  }

  function draw() {
    test.disabled = isBusy || !field.value.trim();
    use.hidden = !isNew();
    use.disabled = !tried?.works;
    fill(state,
      isBusy ? h('p', {}, 'Đang kiểm tra…') : tried ? verdict(tried) : !field.value.trim() ? h('p', {}, missingTool(kind)) : isNew() && h('p', {}, 'Bấm Kiểm tra trước khi áp dụng.'),
      tool && isNew() && h('p', {}, 'Đang dùng: ', h('code', {}, tool.path)));
  }

  const card = h('div', { class: 'sheet tool-card' },
    h('div', { class: 'tool-card__top' }, h('h3', {}, TOOL_NAMES[kind]),
      tool?.chosen && button('Dùng bản tự tìm', { kind: 'quiet', onclick: () => apply('') })),
    h('div', { class: 'tool-card__path' }, field, button('Chọn file', { onclick: browse }, 'open'), test, use),
    state,
    ['cpp', 'c'].includes(kind) && flags(kind));
  draw();
  // What is in use is checked without being asked, so that the marks are there. The rest only on demand
  if (tool && ['cpp', 'python'].includes(kind)) run(false);
  return card;
}

function flags(kind) {
  const { options } = app.settings;
  const field = h('input', { class: 'mono', value: options[kind] ?? '', spellcheck: 'false', onchange: () => change({ options: { ...app.settings.options, [kind]: field.value.trim() } }) });
  return h('label', { class: 'field tool-card__flags' }, h('span', {}, 'Tùy chọn khi biên dịch'), field);
}

function verdict({ version, works, standards, message }) {
  if (!version) return h('p', { class: 'ink-wrong' }, 'File này không phải trình biên dịch đó, hoặc không chạy được.');
  return [
    h('p', {}, version),
    standards.length > 0 && h('ul', { class: 'standards' }, standards.map((one) =>
      h('li', { class: one.works ? 'ink-right' : 'ink-wrong' }, icon(one.works ? 'check' : 'close', 16), one.name, h('span', { class: 'off-screen' }, one.works ? 'dùng được' : 'không dùng được')))),
    !standards.length && h('p', { class: works ? 'ink-right' : 'ink-wrong' }, works ? 'Chạy thử được.' : 'Chạy thử bị lỗi.'),
    !works && message && h('pre', { class: 'tool-card__message' }, message),
  ];
}

/** How to get a compiler, with the command or the page at hand. */
export function missingTool(kind) {
  const { text, command, link: address } = howToInstall(kind, app.system);
  return h('span', {}, `Chưa có. ${text} `,
    command && h('button', { type: 'button', class: 'command', title: 'Chép lệnh', onclick: () => copyText(command, 'Đã chép lệnh') }, command, icon('copy', 14)),
    address && link(address, 'Mở trang tải'));
}
