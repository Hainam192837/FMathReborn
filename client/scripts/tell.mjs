/**
 * Shows the errors of a log on the page of the run, which everybody can read. Logs need a login.
 *
 *   node scripts/tell.mjs TITLE LOG
 */

import { readFileSync } from 'node:fs';

const [title, file] = process.argv.slice(2);
const lines = readFileSync(file, 'utf8').split(/\r?\n/);
const isBad = (line) => /^error|panicked at|^test .*FAILED|Error:/.test(line);
const wanted = lines.filter((_, index) => lines.slice(Math.max(0, index - 12), index + 1).some(isBad)).join('\n').slice(0, 3500);
const text = wanted || lines.join('\n').slice(-3000);
console.log(`::error title=${title}::${text.replaceAll('%', '%25').replaceAll('\n', '%0A')}`);
