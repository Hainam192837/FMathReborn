/**
 * Drives the real program through WebDriver: WebKitWebDriver on Linux, msedgedriver on Windows.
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
  for (let tries = 0; tries < 120; tries += 1) {
    const answer = await fetch(`http://${DEBUGGER}/json/version`).catch(() => null);
    if (answer?.ok) return child;
    if (child.exitCode !== null) throw new Error(`The program ended by itself with code ${child.exitCode}`);
    await pause(250);
  }
  const list = "Get-CimInstance Win32_Process | Where-Object Name -match 'fmath|webview' | Select-Object -First 2 | ForEach-Object CommandLine";
  throw new Error(`The program shows no page:\n${execFileSync('powershell', ['-Command', list], { encoding: 'utf8' })}`);
}

/** Closes the window the way a person does, and waits until the program has ended. */
async function shut(child) {
  if (child.exitCode !== null) return;
  const ended = new Promise((resolve) => child.once('exit', resolve));
  execFileSync('taskkill', ['/pid', String(child.pid)], { stdio: 'ignore' });
  const late = pause(8000).then(() => 'late');
  if (await Promise.race([ended, late]) === 'late') throw new Error('The program does not close');
}

/** Starts the program and waits until its page is there. */
export async function start(driver, program, args = []) {
  const child = windows ? await open(program, args) : null;
  const alwaysMatch = windows
    ? { browserName: 'webview2', 'ms:edgeOptions': { debuggerAddress: DEBUGGER } }
    : { 'webkitgtk:browserOptions': { binary: program, args } };
  const { sessionId } = await call(driver, 'POST', '/session', { capabilities: { alwaysMatch } });
  const ask = (method, path, body) => call(driver, method, `/session/${sessionId}${path}`, body);

  const app = {
    /** Runs a function in the page. It may be async. */
    async run(code, ...args_) {
      const script = `const done = arguments[arguments.length - 1];
        Promise.resolve().then(() => (${code}).apply(null, [].slice.call(arguments, 0, -1)))
          .then((value) => done({ value: value === undefined ? null : value }), (error) => done({ error: String(error && error.stack || error) }));`;
      const answer = await ask('POST', '/execute/async', { script, args: args_ });
      if (answer.error) throw new Error(answer.error);
      return answer.value;
    },
    /** Waits until the function gives something other than false or null. */
    async until(what, code, ...args_) {
      const end = Date.now() + 12000;
      for (;;) {
        const value = await app.run(code, ...args_);
        if (value) return value;
        if (Date.now() > end) throw new Error(`Waited too long for ${what}. The page says:\n${await app.text('body')}`);
        await pause(100);
      }
    },
    text: (selector) => app.run((css) => document.querySelector(css)?.innerText ?? '', selector),
    see: (words, selector = 'body') =>
      app.until(`“${words}”`, (css, text) => [...document.querySelectorAll(css)].some((node) => node.innerText.includes(text)), selector, words),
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
      if (child) await shut(child);
      await ask('DELETE', '').catch((error) => {
        // On Windows the program is gone already
        if (!child) throw error;
      });
    },
  };
  await app.until('the page', () => document.querySelector('#app')?.children.length > 0);
  return app;
}
