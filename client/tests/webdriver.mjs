/**
 * Drives the real program through WebDriver: WebKitWebDriver on Linux, msedgedriver on Windows. There is none for
 * macOS, so there the program itself runs the scripts, see src-tauri/src/driver.rs.
 * Only what the tests need, so that they need no packages.
 */

import { execFileSync, spawn } from 'node:child_process';
import { writeFile } from 'node:fs/promises';

const ELEMENT = 'element-6066-11e4-a52e-4f735466cecf';
export const pause = (time) => new Promise((resolve) => setTimeout(resolve, time));

async function call(driver, method, path, body) {
  const response = await fetch(`${driver}${path}`, { method, body: body && JSON.stringify(body), headers: { 'Content-Type': 'application/json' } });
  const { value } = await response.json();
  if (!response.ok) throw new Error(`${value.error}: ${value.message}`);
  return value;
}

const windows = process.platform === 'win32';
const DEBUGGER = '127.0.0.1:18766';

/**
 * Starts the program on Windows, for the driver to join. The page listens on DEBUGGER only when Windows is told so:
 * see the policy AdditionalBrowserArguments in .github/workflows/client.yml.
 */
async function open(program, args) {
  const child = spawn(program, args, { stdio: 'ignore' });
  // The first window after a build took more than 30 seconds on GitHub once
  for (const end = Date.now() + 90000; Date.now() < end; await pause(250)) {
    const answer = await fetch(`http://${DEBUGGER}/json/version`, { signal: AbortSignal.timeout(5000) }).catch(() => null);
    if (answer?.ok) return child;
    if (child.exitCode !== null) throw new Error(`The program ended by itself with code ${child.exitCode}`);
  }
  const list = "Get-CimInstance Win32_Process | Where-Object Name -match 'fmath|webview' | Select-Object -First 2 | ForEach-Object CommandLine; "
    + "Get-NetTCPConnection -LocalPort 18766 -ErrorAction SilentlyContinue | ForEach-Object { \"$($_.LocalAddress) $($_.State)\" }";
  throw new Error(`The program shows no page:\n${execFileSync('powershell', ['-Command', list], { encoding: 'utf8' })}`);
}

/** Closes the window the way a person does, and waits until the program has ended. */
async function shut(child, ask) {
  if (child.exitCode !== null) return;
  const ended = new Promise((resolve) => child.once('exit', resolve));
  ask();
  const late = pause(8000).then(() => 'late');
  if (await Promise.race([ended, late]) === 'late') throw new Error('The program does not close');
}

/** What the tests do with a page. `run`, `click`, `type`, `press`, `picture` and `close` differ from driver to driver. */
function reader(run) {
  return {
    /** Waits until the function gives something other than false or null. */
    async until(what, code, ...args) {
      const end = Date.now() + 12000;
      for (;;) {
        const value = await run(code, ...args);
        if (value) return value;
        if (Date.now() > end) throw new Error(`Waited too long for ${what}. The page says:\n${await this.text('body')}`);
        await pause(100);
      }
    },
    text: (selector) => run((css) => document.querySelector(css)?.innerText ?? '', selector),
    see(words, selector = 'body') {
      return this.until(`“${words}”`, (css, text) => [...document.querySelectorAll(css)].some((node) => node.innerText.includes(text)), selector, words);
    },
  };
}

/** Starts a program that was built with the feature "driver". */
async function startDirect(program, args) {
  const child = spawn(program, args, { stdio: ['ignore', 'inherit', 'inherit'] });
  const send = async (path, body = '') => (await fetch(`http://${DEBUGGER}${path}`, { method: 'POST', body })).json();
  let count = 0;

  async function run(code, ...args_) {
    count += 1;
    // The page keeps the answer until it is asked for, because the code may take a while
    await send('/', `(() => {
      const answers = (window.answersForDriver ??= {});
      Promise.resolve().then(() => (${code}).apply(null, ${JSON.stringify(args_)}))
        .then((value) => { answers[${count}] = { value: value === undefined ? null : value }; }, (error) => { answers[${count}] = { error: String((error && error.stack) || error) }; });
      return null;
    })()`);
    for (const end = Date.now() + 20000; Date.now() < end; await pause(15)) {
      const text = await send('/', `JSON.stringify((window.answersForDriver ?? {})[${count}] ?? null)`);
      const answer = JSON.parse(text ?? 'null');
      if (answer?.error) throw new Error(answer.error);
      if (answer) return answer.value;
    }
    throw new Error('The page does not answer');
  }

  const app = {
    run,
    ...reader(run),
    click: (selector, words = '') => app.until(`${selector} ${words}`, (css, text) => {
      const found = [...document.querySelectorAll(css)].find((node) => node.innerText.includes(text) && node.getClientRects().length && !node.disabled);
      found?.scrollIntoView({ block: 'nearest' });
      found?.focus();
      found?.click();
      return Boolean(found);
    }, selector, words),
    type: (selector, text) => app.until(selector, (css, more) => {
      const field = document.querySelector(css);
      if (!field) return false;
      field.focus();
      return document.execCommand('insertText', false, more);
    }, selector, text),
    async press(...names) {
      const key = names.at(-1);
      await run((name, control) => {
        (document.activeElement ?? document.body).dispatchEvent(new KeyboardEvent('keydown', { key: name, ctrlKey: control, bubbles: true, cancelable: true }));
      }, key, names.includes('Control'));
    },
    async picture(file) {
      if (process.platform === 'darwin') execFileSync('screencapture', ['-x', file]);
    },
    close: () => shut(child, () => send('/close').catch(() => {})),
  };

  for (let tries = 0; ; tries += 1) {
    if (child.exitCode !== null) throw new Error(`The program ended by itself with code ${child.exitCode}`);
    if (await run(() => document.querySelector('#app')?.children.length > 0).catch(() => false)) return app;
    if (tries > 120) throw new Error('The program shows no page');
    await pause(250);
  }
}

/** Starts the program and waits until its page is there. */
export async function start(driver, program, args = []) {
  if (driver === 'direct') return startDirect(program, args);
  const child = windows ? await open(program, args) : null;
  const alwaysMatch = windows
    ? { browserName: 'webview2', 'ms:edgeOptions': { debuggerAddress: DEBUGGER } }
    : { 'webkitgtk:browserOptions': { binary: program, args } };
  const { sessionId } = await call(driver, 'POST', '/session', { capabilities: { alwaysMatch } });
  const ask = (method, path, body) => call(driver, method, `/session/${sessionId}${path}`, body);

  /** Runs a function in the page. It may be async. */
  async function run(code, ...args_) {
    const script = `const done = arguments[arguments.length - 1];
      Promise.resolve().then(() => (${code}).apply(null, [].slice.call(arguments, 0, -1)))
        .then((value) => done({ value: value === undefined ? null : value }), (error) => done({ error: String(error && error.stack || error) }));`;
    const answer = await ask('POST', '/execute/async', { script, args: args_ });
    if (answer.error) throw new Error(answer.error);
    return answer.value;
  }

  const app = {
    run,
    ...reader(run),
    /** Clicks the way a person does, on the element with these words in it. */
    async click(selector, words = '') {
      const found = await app.until(`${selector} ${words}`, (css, text) =>
        [...document.querySelectorAll(css)].find((node) => node.innerText.includes(text) && node.getClientRects().length && !node.disabled), selector, words);
      await ask('POST', `/element/${found[ELEMENT]}/click`, {});
    },
    async type(selector, text) {
      const found = await app.until(selector, (css) => document.querySelector(css), selector);
      await ask('POST', `/element/${found[ELEMENT]}/value`, { text });
    },
    /** Presses keys together: press('Control', 'Enter'). */
    async press(...names) {
      const codes = { Control: '\uE009', Shift: '\uE008', Alt: '\uE00A', Enter: '\uE007', Escape: '\uE00C', Tab: '\uE004', F9: '\uE039', End: '\uE010' };
      const keys = names.map((name) => codes[name] ?? name);
      const actions = [...keys.map((value) => ({ type: 'keyDown', value })), ...keys.reverse().map((value) => ({ type: 'keyUp', value }))];
      await ask('POST', '/actions', { actions: [{ type: 'key', id: 'keys', actions }] });
    },
    async picture(file) {
      await writeFile(file, Buffer.from(await ask('GET', '/screenshot'), 'base64'));
    },
    async close() {
      if (child) await shut(child, () => execFileSync('taskkill', ['/pid', String(child.pid)], { stdio: 'ignore' }));
      await ask('DELETE', '').catch((error) => {
        // On Windows the program is gone already
        if (!child) throw error;
      });
    },
  };
  await app.until('the page', () => document.querySelector('#app')?.children.length > 0);
  return app;
}
