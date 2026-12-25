/** Where problems are solved: the statement, the code, and below it the tests, the verdict and the duel. */

import { ask, askText, button, copyText, fill, h, icon, iconButton, select, toast } from '../dom.js';
import { createEditor, markMistakes, monacoLanguage, readMistakes } from '../editor.js';
import { native } from '../native.js';
import { back, go } from '../router.js';
import { app, bus, change, currentContest, favouriteLanguage, get, getKept, hideMenu, isMenuHidden, language, languages, post, runKey, serverNow, setCurrentContest, shortcut } from '../state.js';
import { drawStatement, link } from '../statement.js';
import { clock, explain, explainRun, limitMemory, limitTime, memory, number, resultName, seconds, since } from '../words.js';
import { remember } from './contest-problems.js';
import { trouble } from './parts.js';
import { cell, verdict, watch } from './result.js';
import { missingTool } from './settings.js';

const FREE = { name: 'Viết nháp', samples: [], languages: null, time_limit: 5, memory_limit: 512 * 1024, io: { method: 'standard' }, statement: '' };

const ROLES = { solution: 'Bài làm', brute: 'Bài chắc đúng', generator: 'Sinh test' };

const GENERATORS = {
  'C++': `#include <bits/stdc++.h>

using namespace std;

int main(int argc, char *argv[]) {
    // Mỗi lượt có một số riêng, nên test của mỗi lượt khác nhau
    mt19937 rng(atoi(argv[1]));

    int n = rng() % 8 + 1;
    cout << n << '\\n';
    for (int i = 0; i < n; i++) cout << rng() % 20 + 1 << ' ';
    cout << '\\n';
}
`,
  Python: `import random
import sys

# Mỗi lượt có một số riêng, nên test của mỗi lượt khác nhau
random.seed(int(sys.argv[1]))

n = random.randint(1, 8)
print(n)
print(*[random.randint(1, 20) for _ in range(n)])
`,
};

const template = (key, role) => {
  const { common_name: common, template: text } = language(key);
  return (role === 'generator' && GENERATORS[common]) || text.replaceAll('\r\n', '\n');
};

/** The languages that a program on this computer can be tried in. */
const canRunHere = (key) => /^(CPP(\d+|THEMIS)|C|C11|PY3|PYPY3|PAS|JAVA\d*|GO|RUST)$/.test(key);

const makeId = () => Math.random().toString(36).slice(2, 10);

/** A bar to drag between two panes. */
function splitter(kind, start, move) {
  const bar = h('div', { class: `split split-${kind}`, role: 'separator', 'aria-orientation': kind === 'x' ? 'vertical' : 'horizontal', tabindex: '0' });
  let size = start;
  const set = (value) => {
    size = Math.min(80, Math.max(15, value));
    move(size);
  };
  bar.addEventListener('pointerdown', (event) => {
    event.preventDefault();
    bar.setPointerCapture(event.pointerId);
    const area = bar.parentElement.getBoundingClientRect();
    const drag = (now) => set(kind === 'x' ? ((now.clientX - area.left) / area.width) * 100 : ((area.bottom - now.clientY) / area.height) * 100);
    const end = () => {
      bar.removeEventListener('pointermove', drag);
      bar.removeEventListener('pointerup', end);
      bar.removeEventListener('pointercancel', end);
      change(kind === 'x' ? { left: size } : { bottom: size });
    };
    bar.addEventListener('pointermove', drag);
    bar.addEventListener('pointerup', end);
    bar.addEventListener('pointercancel', end);
  });
  bar.addEventListener('keydown', (event) => {
    const step = { ArrowLeft: -3, ArrowRight: 3, ArrowUp: 3, ArrowDown: -3 }[event.key];
    if (!step) return;
    set(size + step);
    change(kind === 'x' ? { left: size } : { bottom: size });
  });
  return bar;
}

export default async function workspace(place, params) {
  const { problem: code, contest: contestKey, order, from } = params;
  const key = code ? `p:${code}` : contestKey ? `c:${contestKey}:${order}` : 'free';
  const path = code ? `/problems/${code}` : `/contests/${contestKey}/problems/${order}`;

  // The menu stays beside the problems of the contest that is going on
  const hasMenu = Boolean(contestKey) && currentContest()?.key === contestKey;

  let problem = FREE;
  let isOld = false;
  if (key !== 'free') {
    fill(place, h('div', { class: 'loading' }, 'Đang mở đề…'));
    try {
      ({ data: problem, old: isOld } = await getKept(key, path));
    } catch (failure) {
      fill(place, h('div', { class: 'ws-lost' }, trouble(failure, () => go('workspace', params, { replace: true })), button('Quay lại', { onclick: () => back() }, 'back')));
      return undefined;
    }
  }
  if (hasMenu) remember(contestKey, order);
  if (problem.participation !== undefined && !isOld) setCurrentContest(problem.participation);

  const allowed = problem.languages?.map((row) => row.key) ?? null;
  const limits = (languageKey) => {
    const own = problem.languages?.find((row) => row.key === languageKey);
    return { time: own?.time_limit ?? problem.time_limit, memory: own?.memory_limit ?? problem.memory_limit };
  };
  const files = problem.io?.method === 'standard' || !problem.io ? {} : { input: problem.io.input, output: problem.io.output };

  // ------------------------------------------------------------------------------------------------ the draft

  const draft = (await native.take('drafts', key)) ?? {};
  draft.tabs ??= [];
  draft.tests ??= [];
  let isTouched = false;

  function addTab(role, languageKey, source, name) {
    const tab = { id: makeId(), role, name: name ?? ROLES[role], language: languageKey, source: source ?? template(languageKey, role) };
    draft.tabs.push(tab);
    return tab;
  }
  if (!draft.tabs.some((tab) => tab.role === 'solution')) addTab('solution', favouriteLanguage(allowed));
  if (from) {
    const same = draft.tabs.find((tab) => tab.role === 'solution' && tab.source === from.source);
    const tab = same ?? addTab('solution', from.language, from.source, `Bài nộp ${from.id}`);
    draft.open = tab.id;
    // Only the first time: coming back here must not add it again
    delete params.from;
  }

  let saving;
  const save = async () => {
    clearTimeout(saving);
    saving = null;
    if (!isTouched) return;
    try {
      await native.put('drafts', key, draft);
      const recent = ((await native.take('drafts', 'recent')) ?? []).filter((entry) => entry.key !== key);
      const { from: _, ...where } = params;
      if (key !== 'free') recent.unshift({ key, title: problem.contest ? `${problem.name}, ${problem.contest.name}` : problem.name, params: where, at: Date.now() });
      await native.put('drafts', 'recent', recent.slice(0, 12));
    } catch (error) {
      toast(`Không lưu được nháp: ${error}`, 'bad');
    }
  };
  const touch = () => {
    isTouched = true;
    if (!saving) saving = setTimeout(save, 700);
  };

  const tab = () => draft.tabs.find((one) => one.id === draft.open) ?? draft.tabs[0];
  /** The solution that is open, or the one that was open last. */
  let lastSolution = null;
  const solution = () => {
    const open = tab();
    if (open.role === 'solution') return open;
    return draft.tabs.find((one) => one.id === lastSolution && one.role === 'solution') ?? draft.tabs.find((one) => one.role === 'solution');
  };

  // ------------------------------------------------------------------------------------------------ the frame

  const tabBar = h('div', { class: 'ws-tabs__list', role: 'tablist' });
  const languagePlace = h('div');
  const editorPlace = h('div', { class: 'ws-editor' });
  const panelBar = h('div', { class: 'ws-panel__bar' });
  const panel = h('div', { class: 'ws-panel__body' });
  const timer = h('strong', { class: 'ws-timer' });
  const others = h('nav', { class: 'ws-others', 'aria-label': 'Các bài trong cuộc thi', onwheel: (event) => { others.scrollLeft += event.deltaY; } });

  const runButton = button('Chạy thử', { kind: 'plain', title: runKey(), onclick: () => run() }, 'play');
  const submitButton = button('Nộp bài', { kind: 'main', title: shortcut('Enter'), onclick: () => submit() }, 'send');
  submitButton.disabled = problem.can_submit === false;

  const facts = () => {
    const { time, memory: size } = limits(solution().language);
    const io = files.input ? `Đọc file ${files.input}, ghi file ${files.output}` : problem.io?.method === 'standard' && 'Đọc từ bàn phím, in ra màn hình';
    return h('ul', { class: 'ws-facts' }, h('li', {}, limitTime(time)), h('li', {}, limitMemory(size)), h('li', {}, `${number(problem.points)} điểm`), io && h('li', {}, io),
      typeof problem.submissions_left === 'number' && h('li', {}, problem.submissions_left ? `Còn ${problem.submissions_left} lượt nộp` : 'Hết lượt nộp'));
  };
  const factsPlace = h('div');

  const statementPane = key === 'free' ? null : h(
    'section',
    { class: 'ws-statement', 'aria-label': 'Đề bài', tabindex: '0' },
    isOld && h('p', { class: 'ws-old' }, 'Không có mạng. Đây là bản đề đã lưu lần trước.'),
    h('h1', {}, problem.name),
    factsPlace,
    drawStatement(problem.statement),
    h('p', { class: 'ws-web' }, link(problem.url, 'Xem trên web')),
  );
  const codePane = h(
    'section',
    { class: 'ws-code' },
    h('div', { class: 'ws-tabs' }, tabBar, languagePlace,
      iconButton('open', `Mở file (${shortcut('O')})`, { onclick: () => openFile() }),
      iconButton('save', 'Lưu ra file', { onclick: () => saveFile() })),
    editorPlace,
    splitter('y', app.settings.bottom, (size) => codePane.style.setProperty('--bottom', `${size}%`)),
    h('div', { class: 'ws-panel' }, panelBar, panel),
  );
  codePane.style.setProperty('--bottom', `${app.settings.bottom}%`);
  const body = h('div', { class: `ws-body ${statementPane ? '' : 'ws-body-free'}` });
  if (statementPane) body.append(statementPane, splitter('x', app.settings.left, (size) => body.style.setProperty('--left', `${size}%`)));
  body.style.setProperty('--left', `${app.settings.left}%`);
  body.append(codePane);

  const leaveHere = () => (contestKey ? go('contest', { key: contestKey }) : back(key === 'free' ? 'tools' : 'problems'));
  const menuButton = iconButton('menu', '', { onclick: () => hideMenu(!isMenuHidden()) });
  const drawMenuButton = () => {
    const label = isMenuHidden() ? 'Hiện menu' : 'Ẩn menu';
    menuButton.title = label;
    menuButton.setAttribute('aria-label', label);
    menuButton.setAttribute('aria-expanded', String(!isMenuHidden()));
  };
  drawMenuButton();
  fill(
    place,
    h('header', { class: 'ws-top' },
      hasMenu ? menuButton : iconButton('back', contestKey ? 'Về cuộc thi' : 'Quay lại', { onclick: leaveHere }),
      h('strong', { class: 'ws-top__name' }, problem.contest?.name ?? problem.name),
      others,
      h('span', { class: 'ws-top__space' }),
      timer,
      runButton,
      key !== 'free' && submitButton),
    body,
  );

  // ------------------------------------------------------------------------------------------------ the editor

  const { monaco, editor } = await createEditor(editorPlace);
  const models = new Map();
  const views = new Map();

  function model(one) {
    if (!models.has(one.id)) {
      const made = monaco.editor.createModel(one.source, monacoLanguage(one.language));
      made.onDidChangeContent(() => {
        one.source = made.getValue(monaco.editor.EndOfLinePreference.LF);
        monaco.editor.setModelMarkers(made, 'fmath', []);
        touch();
      });
      models.set(one.id, made);
    }
    return models.get(one.id);
  }

  function openTab(one) {
    const before = tab();
    if (editor.getModel()) views.set(before.id, editor.saveViewState());
    if (one.role === 'solution') lastSolution = one.id;
    draft.open = one.id;
    editor.setModel(model(one));
    const view = views.get(one.id);
    if (view) editor.restoreViewState(view);
    drawTabs();
    editor.focus();
  }

  function drawTabs() {
    const open = tab();
    fill(
      tabBar,
      draft.tabs.map((one) => h(
        'span',
        { class: `ws-tab ws-tab-${one.role}`, data: one === open ? { open: '' } : {} },
        h('button', { type: 'button', role: 'tab', 'aria-selected': String(one === open), title: 'Bấm đúp để đổi tên', onclick: () => openTab(one), ondblclick: () => rename(one) }, one.name),
        draft.tabs.length > 1 && h('button', { type: 'button', class: 'ws-tab__close', 'aria-label': `Đóng ${one.name}`, onclick: () => closeTab(one) }, icon('close', 14)),
      )),
      iconButton('plus', 'Thêm bản nháp', { onclick: newTab }),
    );
    const choices = (open.role === 'solution' ? languages().filter((row) => !allowed || allowed.includes(row.key)) : languages().filter((row) => canRunHere(row.key)))
      .map((row) => [row.key, row.name]);
    if (!choices.some(([value]) => value === open.language)) choices.push([open.language, language(open.language).name]);
    fill(languagePlace, select('Ngôn ngữ', choices, open.language, (picked) => setLanguage(open, picked)));
    submitButton.disabled = problem.can_submit === false || open.role !== 'solution';
    submitButton.title = open.role === 'solution' ? shortcut('Enter') : 'Mở tab bài làm để nộp';
    if (statementPane) fill(factsPlace, facts());
  }

  function setLanguage(one, picked) {
    const isUntouched = !one.source.trim() || one.source === template(one.language, one.role);
    one.language = picked;
    monaco.editor.setModelLanguage(model(one), monacoLanguage(picked));
    if (isUntouched) model(one).setValue(template(picked, one.role));
    if (one.role === 'solution') change({ language: picked });
    touch();
    drawTabs();
  }

  function newTab() {
    const count = draft.tabs.filter((one) => one.role === 'solution').length;
    openTab(addTab('solution', solution().language, undefined, `Bản ${count + 1}`));
    touch();
  }

  async function rename(one) {
    const name = await askText({ title: 'Đổi tên bản nháp', label: 'Tên', value: one.name, yes: 'Đổi tên' });
    if (!name?.trim()) return;
    one.name = name.trim().slice(0, 40);
    touch();
    drawTabs();
  }

  async function closeTab(one) {
    const isEmpty = !one.source.trim() || one.source === template(one.language, one.role);
    if (!isEmpty && !(await ask({ title: `Xóa “${one.name}”?`, text: 'Code trong bản nháp này sẽ mất.', yes: 'Xóa', danger: true }))) return;
    if (one.role === 'solution' && draft.tabs.filter((other) => other.role === 'solution').length === 1) addTab('solution', one.language);
    const place = draft.tabs.indexOf(one);
    draft.tabs.splice(place, 1);
    models.get(one.id)?.dispose();
    models.delete(one.id);
    views.delete(one.id);
    if (draft.open === one.id || !draft.tabs.some((other) => other.id === draft.open)) openTab(draft.tabs[Math.max(0, place - 1)]);
    else drawTabs();
    touch();
  }

  function takeSource(name, text) {
    const ending = name.split('.').pop().toLowerCase();
    const sameKind = (row) => row.extension === ending || (ending === 'cc' && row.extension === 'cpp');
    const now = tab();
    const picked = sameKind(language(now.language)) ? now.language : languages().find((row) => sameKind(row) && (!allowed || allowed.includes(row.key)))?.key ?? now.language;
    openTab(addTab('solution', picked, text, name.slice(0, 40)));
    touch();
  }

  async function openFile() {
    try {
      const file = await native.openSource();
      if (file) takeSource(file.name, file.text);
    } catch (error) {
      toast(error === 'too_large' ? 'File này lớn hơn 1 MB, không phải code.' : `Không mở được file: ${error}`, 'bad');
    }
  }

  async function saveFile() {
    const one = tab();
    const name = `${(code ?? (contestKey ? `${contestKey}-${problem.label}` : 'nhap'))}${one.role === 'solution' ? '' : `-${one.role}`}.${language(one.language).extension}`;
    try {
      if (await native.saveSource(name, one.source)) toast('Đã lưu file');
    } catch (error) {
      toast(`Không lưu được file: ${error}`, 'bad');
    }
  }

  codePane.addEventListener('drop', async (event) => {
    const file = event.dataTransfer?.files?.[0];
    if (!file) return;
    if (file.size > 1 << 20) toast('File này lớn hơn 1 MB, không phải code.', 'bad');
    else takeSource(file.name, (await file.text()).replaceAll('\r\n', '\n'));
  });

  // ------------------------------------------------------------------------------------------------ the panel

  const PANELS = [['tests', 'Test'], ...(key === 'free' ? [] : [['judge', 'Kết quả chấm']]), ['duel', 'Đối chiếu']];
  let openPanel = 'tests';

  function showPanel(name) {
    openPanel = name;
    fill(panelBar, h('div', { class: 'ws-panel__tabs', role: 'tablist' }, PANELS.map(([value, label]) =>
      h('button', { type: 'button', role: 'tab', 'aria-selected': String(value === name), onclick: () => showPanel(value) }, label))));
    ({ tests: drawTests, judge: drawJudge, duel: drawDuel })[name]();
  }

  // -- tests on this computer

  const samples = problem.samples.map((sample) => ({ input: sample.input, expected: sample.output }));
  const tests = () => [...samples, ...draft.tests];
  let chosen = 0;
  let trying = null;
  let reports = [];
  let cannotRun = null;

  const stateOf = (index) => {
    const report = reports[index];
    if (trying && !report) return index === trying.index ? 'running' : 'wait';
    if (!report) return 'idle';
    if (report.correct === null) return report.end === 'finished' ? 'done' : 'wrong';
    return report.correct && report.end === 'finished' ? 'right' : 'wrong';
  };

  function summary() {
    if (trying) return trying.words;
    if (!reports.length) return '';
    const compared = reports.filter((report) => report && (report.correct !== null || report.end !== 'finished'));
    if (!compared.length) return 'Đã chạy xong.';
    const right = compared.filter((report) => report.correct && report.end === 'finished').length;
    return right === compared.length ? `Đúng cả ${right} test.` : `Đúng ${right} trên ${compared.length} test.`;
  }

  function drawTests() {
    if (openPanel !== 'tests') return;
    const all = tests();
    chosen = Math.min(chosen, Math.max(0, all.length - 1));
    const bar = h('div', { class: 'cells' }, all.map((_, index) =>
      cell(index + 1, stateOf(index), { type: 'button', 'aria-pressed': String(index === chosen), 'aria-label': `Test ${index + 1}`, onclick: () => { chosen = index; drawTests(); } })),
      h('button', { type: 'button', class: 'cell cell-add', title: 'Thêm test của bạn', 'aria-label': 'Thêm test của bạn', onclick: () => addTest('', '') }, icon('plus', 16)),
      h('span', { class: 'ws-summary', role: 'status' }, summary()));
    fill(panel, bar, cannotRun ?? (all.length ? drawTest(all[chosen], chosen) : h('p', { class: 'ws-hint' }, 'Đề này không có test mẫu. Bấm dấu cộng để thêm test của bạn.')));
  }

  const longText = (text, props = {}) => h('textarea', { spellcheck: 'false', wrap: 'off', value: text, ...props });

  function pane(name, content, ...more) {
    return h('div', { class: 'io' }, h('div', { class: 'io__top' }, h('span', {}, name), more), content);
  }

  function drawTest(test, index) {
    const isOwn = index >= samples.length;
    const report = reports[index];
    const edit = (field) => (event) => {
      test[field] = event.target.value;
      reports[index] = undefined;
      touch();
    };
    const input = longText(test.input, isOwn ? { oninput: edit('input'), placeholder: 'Dữ liệu vào' } : { readonly: true });
    const expected = longText(test.expected ?? '', isOwn ? { oninput: edit('expected'), placeholder: 'Bỏ trống nếu chỉ muốn xem code in ra gì' } : { readonly: true });
    return h('div', { class: 'ios' },
      pane('Dữ liệu vào', input, iconButton('copy', 'Chép', { onclick: () => copyText(test.input) }), isOwn && iconButton('bin', 'Xóa test này', { onclick: () => removeTest(index) })),
      pane('Kết quả đúng', expected),
      drawReport(report, limits(solution().language)));
  }

  function drawReport(report, bounds) {
    if (!report) return pane('Code in ra', h('div', { class: 'io__empty' }, trying ? 'Đang chờ…' : `Bấm ${runKey()} để chạy thử.`));
    const words = [];
    if (report.end !== 'finished') words.push(explainRun(report, bounds));
    else if (report.no_file) words.push(`Code chưa ghi ra file ${files.output}.`);
    else if (report.correct === false && report.difference) {
      const { line, expected, actual } = report.difference;
      if (actual === null) words.push(`Thiếu từ dòng ${line}: đáng lẽ in “${expected}”.`);
      else if (expected === null) words.push(`Thừa từ dòng ${line}: “${actual}”.`);
      else words.push(`Khác ở dòng ${line}: đúng là “${expected}”.`);
    } else if (report.correct === false) words.push('Khác cách xuống dòng.');
    if (report.correct === false && problem.one_answer === false) words.push('Đề này nhận nhiều đáp án, nên khác chưa chắc đã sai.');
    const state = report.end === 'finished' ? (report.correct === null ? 'done' : report.correct ? 'right' : 'wrong') : 'wrong';
    const lines = report.output.split('\n');
    const wrongLine = report.correct === false ? report.difference?.line : null;
    return pane(
      'Code in ra',
      h('div', { class: 'io__out', tabindex: '0' },
        words.length > 0 && h('p', { class: `io__words ink-${state}` }, words.join(' ')),
        h('pre', {}, wrongLine
          ? lines.map((text, index) => h('span', { class: index + 1 === wrongLine ? 'is-wrong' : null }, `${text}\n`))
          : report.output),
        report.cut && h('p', { class: 'io__words' }, 'Còn nữa, nhưng dài quá nên không hiện hết.'),
        report.errors && h('pre', { class: 'io__errors' }, report.errors)),
      h('span', { class: 'io__facts' }, [seconds(report.time), memory(report.memory)].filter(Boolean).join(', ')),
    );
  }

  function addTest(input, expected) {
    draft.tests.push({ input, expected });
    chosen = tests().length - 1;
    cannotRun = null;
    touch();
    showPanel('tests');
    panel.querySelector('.ios textarea')?.focus();
  }

  function removeTest(index) {
    draft.tests.splice(index - samples.length, 1);
    reports.splice(index, 1);
    touch();
    drawTests();
  }

  /** Why nothing could run: no compiler, or a mistake in the source, which is marked in the editor too. */
  function buildTrouble(failure, one) {
    if (failure.problem === 'source') {
      const mistakes = readMistakes(failure.message);
      if (one && models.has(one.id)) markMistakes(monaco, models.get(one.id), mistakes);
      const first = mistakes.find((mistake) => mistake.isError);
      return h('div', { class: 'ws-trouble' },
        h('p', {}, h('strong', { class: 'ink-wrong' }, 'Lỗi biên dịch'), first && ` ở dòng ${first.line}`, first && one && h('button', { type: 'button', class: 'text-link', onclick: () => jump(one, first) }, 'Tới chỗ sai')),
        h('pre', {}, failure.message));
    }
    const words = {
      language: 'Ngôn ngữ này chưa chạy thử được trên máy, nhưng vẫn nộp được.',
      slow: 'Biên dịch quá lâu nên đã dừng.',
      stopped: 'Đã dừng.',
      system: `Không chạy được: ${failure.message}`,
    };
    return h('div', { class: 'ws-trouble' }, h('p', {}, failure.problem === 'missing' ? missingTool(failure.kind) : words[failure.problem] ?? String(failure)));
  }

  function jump(one, { line, column }) {
    openTab(one);
    editor.revealLineInCenter(line);
    editor.setPosition({ lineNumber: line, column });
  }

  const codeOf = (one) => {
    const { common_name: common } = language(one.language);
    const options = common === 'C++' ? app.settings.options.cpp : common === 'C' ? app.settings.options.c : '';
    return { language: one.language, source: one.source, options: options ?? '' };
  };

  async function run() {
    if (trying) {
      trying.stop();
      return;
    }
    if (duelling) return;
    const one = tab().role === 'solution' ? tab() : solution();
    const all = tests().length ? tests() : [{ input: '', expected: null }];
    if (!tests().length) draft.tests.push({ input: '', expected: '' });
    reports = [];
    cannotRun = null;
    const job = native.tryTests(
      {
        code: codeOf(one),
        tests: all.map((test) => ({ input: test.input, expected: test.expected?.trim() || samples.includes(test) ? test.expected : null })),
        files,
        bounds: limits(one.language),
      },
      (step) => {
        if (!trying) return;
        if (step.step === 'building') trying.words = 'Đang biên dịch…';
        else if (step.step === 'running') Object.assign(trying, { index: step.index, words: `Đang chạy test ${step.index + 1}…` });
        else reports[step.index] = step.report;
        drawTests();
      },
    );
    trying = { stop: job.stop, index: -1, words: 'Đang chuẩn bị…' };
    setRunning(true);
    showPanel('tests');
    try {
      await job.done;
    } catch (failure) {
      cannotRun = buildTrouble(failure, one);
    }
    trying = null;
    setRunning(false);
    const firstWrong = reports.findIndex((_, index) => stateOf(index) === 'wrong');
    if (firstWrong >= 0) chosen = firstWrong;
    const python = reports[chosen]?.errors;
    if (python && models.has(one.id)) markMistakes(monaco, models.get(one.id), readMistakes(python));
    drawTests();
  }

  function setRunning(isRunning) {
    runButton.replaceChildren(icon(isRunning ? 'stop' : 'play', 18), isRunning ? 'Dừng' : 'Chạy thử');
  }

  // -- the verdict of the website

  let judged = null;
  let judgedProblem = null;
  let stopWatching = () => {};
  let history = null;

  function drawJudge() {
    if (openPanel !== 'judge') return;
    fill(panel,
      judgedProblem && h('p', { class: 'ws-trouble ink-wrong' }, judgedProblem),
      judged ? verdict(judged.submission, { cheer: judged.isNew }) : !judgedProblem && h('p', { class: 'ws-hint' }, 'Bấm Nộp bài để gửi code cho máy chấm của FMath.'),
      drawHistory());
    if (!history) loadHistory();
  }

  function drawHistory() {
    if (!history?.length) return null;
    return h('div', { class: 'ws-history' }, h('h3', {}, 'Các lần nộp'), h('table', { class: 'rows' }, h('tbody', {}, history.map((one) => h(
      'tr',
      { onclick: () => go('submission', { id: one.id }) },
      h('td', {}, h('strong', { class: `ink-${one.result === 'AC' ? 'right' : one.graded ? 'wrong' : 'wait'}` }, one.graded ? resultName(one.result) : 'Chưa chấm')),
      h('td', { class: 'col-number' }, one.points === null ? '' : `${number(one.points)}/${number(one.max_points)}`),
      h('td', { class: 'col-number' }, language(one.language).name),
      h('td', { class: 'col-when' }, since(one.date)),
    )))));
  }

  async function loadHistory() {
    history = [];
    try {
      const query = code ? { problem: code } : { contest: contestKey, order };
      history = (await get('/submissions', { ...query, page_size: 10 })).items;
      drawJudge();
    } catch {
      history = null;
    }
  }

  async function submit() {
    const one = tab();
    if (submitButton.disabled || key === 'free' || one.role !== 'solution') return;
    if (!one.source.trim()) {
      toast(explain({ code: 'empty_source' }), 'bad');
      return;
    }
    const reopens = /^\s*(?!\/\/)[^\n]*\bfreopen\s*\(/m.test(one.source) && !/#\s*ifn?def/.test(one.source);
    if (reopens && !files.input && !(await ask({
      title: 'Code đang đọc hoặc ghi file',
      text: 'Bài này đọc từ bàn phím và in ra màn hình. Nếu để freopen, máy chấm sẽ không thấy kết quả.',
      yes: 'Vẫn nộp', no: 'Để tôi sửa',
    }))) return;
    submitButton.disabled = true;
    stopWatching();
    save();
    try {
      const { id, submissions_left: left } = await post(`${path}/submit`, { language: one.language, source: one.source });
      judgedProblem = null;
      judged = { isNew: false, submission: { id, status: 'QU', graded: false, delayed: false, tests: [], batches: [], message: '' } };
      history = null;
      if (typeof left === 'number') {
        problem.submissions_left = left;
        fill(factsPlace, facts());
        toast(left ? `Bài này còn ${left} lượt nộp.` : 'Đây là lượt nộp cuối của bài này.');
      }
      stopWatching = watch(id, (submission) => {
        const isDone = submission.graded || submission.delayed;
        judged = { submission, isNew: submission.graded };
        if (isDone) {
          history = null;
          drawOthers();
        }
        drawJudge();
      }, (failure) => {
        judgedProblem = explain(failure);
        drawJudge();
      });
    } catch (failure) {
      judgedProblem = explain(failure);
      judged = null;
    }
    submitButton.disabled = tab().role !== 'solution';
    showPanel('judge');
  }

  // -- the duel with a slow but certain solution

  let duelling = null;
  let duelResult = null;
  let rounds = 1000;

  const helper = (role) => draft.tabs.find((one) => one.role === role);
  const openHelper = (role) => {
    openTab(helper(role) ?? addTab(role, canRunHere(solution().language) ? solution().language : 'CPP17', role === 'brute' ? undefined : template(solution().language, role) || undefined));
    touch();
    drawDuel();
  };

  function drawDuel() {
    if (openPanel !== 'duel') return;
    const isReady = helper('brute') && helper('generator');
    fill(panel, h('div', { class: 'duel' },
      !isReady && h('p', {}, 'Tìm test làm code của bạn sai. Client sinh test ngẫu nhiên, chạy code của bạn và một bài chậm nhưng chắc đúng, rồi so hai kết quả.'),
      h('div', { class: 'duel__row' },
        button(helper('generator') ? 'Mở code sinh test' : 'Viết code sinh test', { onclick: () => openHelper('generator') }, helper('generator') ? 'file' : 'plus'),
        button(helper('brute') ? 'Mở bài chắc đúng' : 'Viết bài chắc đúng', { onclick: () => openHelper('brute') }, helper('brute') ? 'file' : 'plus'),
        select('Số test', [[100, '100 test'], [1000, '1.000 test'], [10000, '10.000 test']], rounds, (value) => { rounds = Number(value); }),
        duelling
          ? button('Dừng', { onclick: () => duelling.stop() }, 'stop')
          : button('Bắt đầu', { kind: 'main', disabled: !isReady, onclick: startDuel }, 'play'),
        h('span', { class: 'ws-summary', role: 'status' }, duelling?.words ?? '')),
      duelResult));
  }

  async function startDuel() {
    if (trying || duelling) return;
    const one = solution();
    duelResult = null;
    const job = native.duel(
      { fighters: { solution: codeOf(one), brute: codeOf(helper('brute')), generator: codeOf(helper('generator')) }, rounds, files, bounds: limits(one.language) },
      (step) => {
        if (!duelling) return;
        const parts = { solution: 'bài làm', brute: 'bài chắc đúng', generator: 'code sinh test' };
        duelling.words = step.step === 'building' ? `Đang biên dịch ${parts[step.part]}…` : `Đã thử ${number(step.rounds)} test, vẫn giống nhau.`;
        drawDuel();
      },
    );
    duelling = { stop: job.stop, words: 'Đang chuẩn bị…' };
    drawDuel();
    try {
      duelResult = drawDuelResult(await job.done, limits(one.language));
    } catch (failure) {
      const guilty = failure.part === 'solution' ? one : helper(failure.part);
      duelResult = h('div', {}, failure.part !== 'solution' && h('p', {}, h('strong', {}, `${ROLES[failure.part]}:`)), buildTrouble(failure, guilty));
    }
    duelling = null;
    drawDuel();
  }

  function drawDuelResult(result, bounds) {
    if (result.result === 'equal') return h('p', { class: 'duel__words ink-right' }, `Giống nhau trên cả ${number(result.rounds)} test.`);
    if (result.result === 'stopped') return h('p', { class: 'duel__words' }, `Đã dừng sau ${number(result.rounds)} test giống nhau.`);
    if (result.result === 'helper') {
      const words = result.report.end === 'finished' ? 'Không in ra gì.' : explainRun(result.report, { time: Math.max(5, bounds.time), memory: Math.max(512 * 1024, bounds.memory) });
      return h('div', { class: 'ws-trouble' }, h('p', {}, h('strong', { class: 'ink-wrong' }, `${ROLES[result.part]} bị lỗi ở lượt ${result.round}. `), words),
        result.report.errors && h('pre', {}, result.report.errors), result.input && pane('Test lúc đó', longText(result.input, { readonly: true })));
    }
    return h('div', {},
      h('div', { class: 'duel__row' }, h('p', { class: 'duel__words ink-wrong' }, `Test thứ ${number(result.round)} cho kết quả khác nhau.`),
        button('Thêm vào test của tôi', { onclick: () => addTest(result.input, result.expected) }, 'plus')),
      h('div', { class: 'ios' }, pane('Dữ liệu vào', longText(result.input, { readonly: true })), pane('Bài chắc đúng in ra', longText(result.expected, { readonly: true })), drawReport(result.report, bounds)));
  }

  // ------------------------------------------------------------------------------------------------ the contest

  let ticking;
  function startClock() {
    if (!problem.participation) return;
    const end = Date.parse(problem.participation.end);
    const tick = () => {
      const left = (end - serverNow()) / 1000;
      timer.replaceChildren(icon('clock', 18), left > 0 ? clock(left) : 'Hết giờ');
      timer.classList.toggle('is-short', left < 300);
      if (left <= 0) clearInterval(ticking);
    };
    tick();
    ticking = setInterval(tick, 500);
  }

  async function drawOthers() {
    if (!contestKey) return;
    try {
      const { problems } = await get(`/contests/${contestKey}`);
      fill(others, (problems ?? []).map((one) => h(
        'button',
        { type: 'button', class: `cell cell-${{ solved: 'right', tried: 'tried', new: 'idle' }[one.state]}`, title: `${one.name}, ${number(one.points)} điểm${one.needed ? `, mở khi đã giải ${one.needed} bài` : ''}`, 'aria-current': one.order === Number(order) ? 'page' : null, disabled: one.needed > 0, onclick: () => one.order !== Number(order) && go('workspace', { contest: contestKey, order: one.order }) },
        one.label,
      )));
      others.querySelector('[aria-current]')?.scrollIntoView({ block: 'nearest', inline: 'center' });
    } catch {
      // The way back to the contest is still there
    }
  }

  // ------------------------------------------------------------------------------------------------ keys

  const onKey = (event) => {
    if (document.querySelector('dialog[open]')) return;
    const control = event.ctrlKey || event.metaKey;
    const act = event.key === 'F9' || (app.system === 'macos' && event.metaKey && event.key.toLowerCase() === 'r') ? run
      : control && event.key === 'Enter' ? submit
        : control && event.key.toLowerCase() === 's' ? () => { isTouched = true; save().then(() => toast('Đã lưu nháp')); }
          : control && event.key.toLowerCase() === 'o' ? openFile : null;
    if (!act) return;
    event.preventDefault();
    event.stopPropagation();
    act();
  };
  window.addEventListener('keydown', onKey, true);
  bus.addEventListener('menu', drawMenuButton);
  window.addEventListener('resize', drawMenuButton);

  openTab(tab());
  showPanel('tests');
  startClock();
  drawOthers();

  return async () => {
    window.removeEventListener('keydown', onKey, true);
    bus.removeEventListener('menu', drawMenuButton);
    window.removeEventListener('resize', drawMenuButton);
    clearInterval(ticking);
    stopWatching();
    trying?.stop();
    duelling?.stop();
    await save();
    editor.dispose();
    for (const one of models.values()) one.dispose();
  };
}
