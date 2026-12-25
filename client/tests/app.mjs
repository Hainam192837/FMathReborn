/**
 * Goes through a student's day in the real program, against a stand-in for the website.
 *
 *   node tests/app.mjs PROGRAM [PICTURES]
 *
 * A WebDriver must listen on DRIVER (http://127.0.0.1:4444). It must have been started with FMATH_CODE_DATA set to an
 * empty folder and FMATH_CODE_SERVER to http://127.0.0.1:18765. Where there is no WebDriver, DRIVER=direct does without,
 * for a program that was built with the feature "driver".
 */

import assert from 'node:assert/strict';
import { mkdir } from 'node:fs/promises';
import path from 'node:path';
import { fakeSite, STUDENT } from './fake-site.mjs';
import { pause, start } from './webdriver.mjs';

const [program, pictures] = process.argv.slice(2);
const driver = process.env.DRIVER ?? 'http://127.0.0.1:4444';
const site = fakeSite(18765);
if (pictures) await mkdir(pictures, { recursive: true });

let app;
let count = 0;
const began = Date.now();

async function step(name, act) {
  try {
    await act();
  } catch (error) {
    if (pictures) await app?.picture(path.join(pictures, 'failed.png')).catch(() => {});
    const words = `${name}: ${error.message}`;
    console.log(`not ok - ${words}`);
    if (process.env.GITHUB_ACTIONS) console.log(`::error title=${process.platform}::${words.replaceAll('%', '%25').replaceAll('\r', '').replaceAll('\n', '%0A')}`);
    await app?.close().catch(() => {});
    process.exit(1);
  }
  count += 1;
  console.log(`ok ${count} - ${name} (${((Date.now() - began) / 1000).toFixed(1)} s)`);
  if (pictures) await pause(300);
  if (pictures) await app.picture(path.join(pictures, `${String(count).padStart(2, '0')}.png`)).catch(() => {});
}

const write = (source) => app.run((text) => { window.monaco.editor.getEditors()[0].getModel().setValue(text); }, source);
const source = () => app.run(() => window.monaco.editor.getEditors()[0].getModel().getValue());
const editorOpen = () => app.until('the editor', () => Boolean(window.monaco?.editor.getEditors()[0]?.getModel()));
const cells = () => app.run(() => [...document.querySelectorAll('.ws-panel .cells button[aria-label^=Test]')].map((node) => node.className));
const choose = (language) => app.run((key) => {
  const list = document.querySelector('.ws-tabs select');
  list.value = key;
  list.dispatchEvent(new Event('change'));
}, language);
const CPP = (sum) => `#include <bits/stdc++.h>\nusing namespace std;\nint main() {\n    long long a, b;\n    cin >> a >> b;\n    cout << ${sum} << "\\n";\n}\n`;

await site.open();
await step('opens on the page to log in', async () => {
  app = await start(driver, program);
  await app.see('Đăng nhập', 'h1');
});
await step('refuses a wrong password', async () => {
  await app.type('[name=username]', STUDENT.username);
  await app.type('[name=password]', 'sai-roi');
  await app.click('.form .btn');
  await app.see('Sai tên đăng nhập hoặc mật khẩu.');
});
await step('logs in and lists the problems', async () => {
  await app.run(() => { document.querySelector('[name=password]').value = ''; });
  await app.type('[name=password]', STUDENT.password);
  await app.click('.form .btn');
  await app.see('Tổng hai số', '.row-link');
  assert.equal(await app.text('.me__name'), STUDENT.username);
});
await step('draws a statement, and nothing dangerous in it', async () => {
  await app.click('.row-link', 'Tổng hai số');
  await editorOpen();
  const found = await app.run(() => ({ formulas: document.querySelectorAll('.statement .katex').length, broken: window.broken === true, scripts: document.querySelectorAll('.statement script, .statement [onclick], .statement [onerror]').length }));
  assert.deepEqual(found, { formulas: 3, broken: false, scripts: 0 });
  assert.match(await source(), /^#include <bits\/stdc\+\+\.h>\n\nusing/);
});
await step('shows where C++ does not compile', async () => {
  await write(CPP('a + '));
  await app.press('F9');
  await app.see('Lỗi biên dịch ở dòng 6');
  const lines = await app.run(() => window.monaco.editor.getModelMarkers({}).map((marker) => marker.startLineNumber));
  assert.ok(lines.includes(6), `marked: ${lines}`);
});
await step('finds a wrong answer', async () => {
  await write(CPP('(int)(a + b + (a > 5))'));
  await app.press('F9');
  await app.see('Đúng 1 trên 2 test.');
  assert.deepEqual((await cells()).map((name) => name.split(' ')[1]), ['cell-right', 'cell-wrong']);
  await app.see('Khác ở dòng 1: đúng là “2000000000”.');
});
await step('runs a right answer', async () => {
  await write(CPP('a + b'));
  await app.press('F9');
  await app.see('Đúng cả 2 test.');
});
await step('stops a program that never ends', async () => {
  await write('int main() { volatile int x = 0; while (true) x = x + 1; }\n');
  await app.press('F9');
  await app.see('Quá giới hạn 1 giây.');
});
await step('runs C++ Themis as the judge does', async () => {
  await choose('CPPTHEMIS');
  await write(`#if __cplusplus != 201402 || !defined(THEMIS) || defined(ONLINE_JUDGE)\n#error\n#endif\n${CPP('a + b')}`);
  await app.press('F9');
  await app.see('Đúng cả 2 test.');
});
await step('runs Python', async () => {
  await choose('PY3');
  await write('print(sum(map(int, input().split())))\n');
  await app.press('F9');
  await app.see('Đúng cả 2 test.');
});
await step('submits and shows the verdict', async () => {
  await app.press('Control', 'Enter');
  await app.see('Đúng hết', '.verdict h2');
  assert.equal(site.state.submissions[0].source, 'print(sum(map(int, input().split())))\n');
  assert.equal(site.state.submissions[0].language, 'PY3');
});
await step('finds a test that breaks a solution', async () => {
  await app.click('[role=tab]', 'Đối chiếu');
  await app.click('.btn', 'Viết code sinh test');
  const offered = await app.run(() => [...document.querySelector('.ws-tabs select').options].map((one) => one.value));
  assert.deepEqual(offered, ['CPP17', 'CPPTHEMIS', 'PY3']);
  await write('import random, sys\nrandom.seed(int(sys.argv[1]))\nprint(random.randint(1, 9), random.randint(1, 9))\n');
  await app.click('.btn', 'Viết bài chắc đúng');
  await write('a, b = map(int, input().split())\nprint(a + b + (a == b))\n');
  await app.click('.btn-main', 'Bắt đầu');
  await app.see('cho kết quả khác nhau');
  await app.click('.btn', 'Thêm vào test của tôi');
  await app.until('a third test', () => document.querySelectorAll('.ws-panel .cells button[aria-label^=Test]').length === 3);
});
await step('keeps the draft and the login when it closes', async () => {
  await app.click('.ws-tab button', 'Bài làm');
  await write('print("nháp còn nguyên")\n');
  await app.run(() => { setTimeout(() => window.dispatchEvent(new Event('fmath-close')), 50); });
  await pause(1500);
  await app.close();
  app = await start(driver, program);
  await app.see('Tổng hai số', '.recent__item');
  await app.click('.recent__item', 'Tổng hai số');
  await editorOpen();
  assert.equal(await source(), 'print("nháp còn nguyên")\n');
});
await step('goes on without a network', async () => {
  await site.close();
  await app.press('Control', 'Enter');
  await app.see('Không kết nối được tới FMath.');
  await app.click('[aria-label="Quay lại"]');
  await app.see('Đây là những bài bạn đã mở trên máy này.');
  await app.click('.row-link', 'Tổng hai số');
  await app.see('Đây là bản đề đã lưu lần trước.');
  await editorOpen();
  await site.open();
  await app.click('[aria-label="Quay lại"]');
  await app.see('2 bài', '.bar__total');
});
const fingers = () => app.run(() => [...document.querySelectorAll('.finger')].map((node) => node.textContent));
await step('takes an exam, and sees nothing but the exam', async () => {
  await app.click('.finger', 'Cuộc thi');
  await app.click('.row-link', 'Kiểm tra giữa kỳ');
  await app.click('.btn', 'Vào thi');
  await app.click('.dialog .btn', 'Vào thi');
  await app.type('.dialog input', 'mo-cua');
  await app.click('.dialog .btn', 'Vào thi');
  // Straight to the first problem, with the menu beside it
  await app.see('Bài 1', '.ws-statement h1');
  // On a small screen it is folded away at first
  if (!(await app.run(() => document.querySelector('.hand').offsetWidth))) await app.click('[aria-label="Hiện menu"]');
  assert.deepEqual(await fingers(), ['Đề bài', 'Cuộc thi', 'Bài nộp', 'Xếp hạng', 'Công cụ']);
  await editorOpen();
  await write('print(sum(map(int, input().split())))\n');
  await app.click('.btn', 'Nộp bài');
  await app.see('Bài này còn 4 lượt nộp.');
  await app.see('Đúng hết', '.verdict h2');
  await app.see('1', '.ws-others .cell-right');
  await app.click('.ws-others .cell', '2');
  await app.see('Bài 2', '.ws-statement h1');
  await editorOpen();
  await app.click('.finger', 'Bài nộp');
  await app.see('Bài 1', '.row-link');
  assert.equal(await app.run(() => document.querySelectorAll('.row-link').length), 1);
  await app.click('.finger', 'Đề bài');
  await app.see('Bài 2', '.ws-statement h1');
  await editorOpen();
  await app.click('[aria-label="Ẩn menu"]');
  assert.equal(await app.run(() => document.querySelector('.hand').offsetWidth), 0);
  await app.click('[aria-label="Hiện menu"]');
  assert.equal(await app.run(() => document.querySelector('.hand').offsetWidth > 100), true);
});
await step('shows the scoreboard of the exam', async () => {
  await app.click('.finger', 'Xếp hạng');
  await app.see('3 lượt tham gia');
  const board = await app.run(() => ({
    mine: document.querySelector('.rank .is-me .rank__name').textContent,
    first: document.querySelector('.rank .is-me .mark-first').textContent,
    cells: [...document.querySelectorAll('.rank tbody .mark-cell')].map((node) => node.className.split(' ')[1]),
  }));
  assert.deepEqual(board, { mine: 'Học SinhBạn', first: '1000:12:40 (2)', cells: ['mark-first', 'mark-part', 'mark-none'] });
  await app.click('.mark-head button', 'Bài 1');
  await app.see('Bài 1', '.ws-statement h1');
  await editorOpen();
});
await step('leaves the exam', async () => {
  await app.click('.finger', 'Cuộc thi');
  await app.click('.btn', 'Rời cuộc thi');
  await app.click('.dialog .btn', 'Rời cuộc thi');
  await app.until('the end of the exam', () => !document.querySelector('.now'));
  assert.deepEqual(await fingers(), ['Bài tập', 'Cuộc thi', 'Bài nộp', 'Xếp hạng', 'Công cụ']);
});
await step('shows the other pages', async () => {
  for (const [finger, words] of [['Bài nộp', 'Đúng (AC)'], ['Xếp hạng', STUDENT.username], ['Công cụ', 'Bảng ASCII'], ['Bài tập', 'Hiệu hai số']]) {
    await app.click('.finger', finger);
    await app.see(words, '.page');
  }
});
await step('shows the account with the rating', async () => {
  await app.click('.me');
  await app.see('Học Sinh', 'h1');
  await app.see('1.680', '.figures dd');
  await app.see('quy hoạch động', '.about-me strong');
  await app.until('the four contests in the chart', () => document.querySelectorAll('.chart__point').length === 4);
});
await step('changes the fonts', async () => {
  await app.click('.me-settings');
  await app.until('the fonts of this computer', () => document.querySelectorAll('[aria-label="Font code"] option').length > 1);
  await app.run(() => {
    for (const [name, value] of [['Cỡ chữ đề bài', '22'], ['Cỡ chữ code', '19']]) {
      const list = document.querySelector(`[aria-label="${name}"]`);
      list.value = value;
      list.dispatchEvent(new Event('change'));
    }
  });
  const sizes = await app.run(() => ['.sample .statement', '.sample pre'].map((one) => getComputedStyle(document.querySelector(one)).fontSize));
  assert.deepEqual(sizes, ['22px', '19px']);
});
await step('tries the compiler, and refuses what is not one', async () => {
  await app.see('C++17', '.standards .ink-right');
  await app.see('C++ Themis', '.standards .ink-right');
  await app.run(() => {
    const field = document.querySelector('.tool-card input');
    field.dataset.old = field.value;
    field.value = `${field.value}-khong-co`;
    field.dispatchEvent(new Event('input'));
  });
  await app.click('.tool-card .btn', 'Kiểm tra');
  await app.see('File này không phải trình biên dịch đó');
  assert.equal(await app.run(() => [...document.querySelectorAll('.tool-card .btn')].find((node) => node.textContent === 'Áp dụng').disabled), true);
});
await step('logs out', async () => {
  await app.click('.me');
  await app.click('.btn', 'Đăng xuất');
  await app.click('.dialog .btn', 'Đăng xuất');
  await app.see('Đăng nhập', 'h1');
});
await app.close().catch(() => {});
await site.close();
if (process.env.GITHUB_ACTIONS) console.log(`::notice title=${process.platform}::${count} steps in the real program passed`);
