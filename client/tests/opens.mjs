/**
 * Starts the program that people get, which nothing can drive, and waits until its page asks the website for news.
 *
 *   node tests/opens.mjs PROGRAM [PICTURE]
 */

import { execFileSync, spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { fakeSite } from './fake-site.mjs';
import { pause } from './webdriver.mjs';

const [program, picture] = process.argv.slice(2);
const site = fakeSite(18765);
await site.open();
const data = await mkdtemp(path.join(os.tmpdir(), 'fmath-code-'));
const child = spawn(program, [], { stdio: 'inherit', env: { ...process.env, FMATH_CODE_DATA: data, FMATH_CODE_SERVER: site.address } });

const isOpen = () => site.state.received.includes('GET /client/info');
for (let tries = 0; tries < 120 && !isOpen() && child.exitCode === null; tries += 1) await pause(250);
await pause(1500);
const [wasOpen, code] = [isOpen(), child.exitCode];
if (picture && process.platform === 'darwin') execFileSync('screencapture', ['-x', picture]);
child.kill();
await site.close();
await rm(data, { recursive: true, force: true });
console.log(wasOpen && code === null ? 'ok - the program opens' : `not ok - the page did not ask for news, code ${code}`);
process.exit(wasOpen && code === null ? 0 : 1);
