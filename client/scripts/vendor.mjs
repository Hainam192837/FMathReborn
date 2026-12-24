/**
 * Gathers what the page needs but this folder does not hold: the editor, the formulas, and the fonts, colours and logo
 * of the website. Everything lands in ui/vendor, which is not committed. Run it after `npm ci` and before building.
 */

import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const client = path.join(path.dirname(fileURLToPath(import.meta.url)), '..');
const site = path.join(process.env.FMATH_ROOT ?? path.join(client, '..'), 'resources');
const modules = path.join(client, 'node_modules');
const vendor = path.join(client, 'ui', 'vendor');

const THEMES = ['cobalt', 'modern', 'pop', 'mono', 'glass', 'finish'];
const LANGUAGES = ['cpp', 'python', 'pascal', 'java', 'go', 'rust', 'kotlin', 'perl'];

async function copy(from, to) {
  await cp(from, path.join(vendor, to), { recursive: true });
}

/** The declarations between the braces of the first rule with this selector, as a map. */
function declarations(css, selector) {
  const start = css.indexOf(`${selector} {`);
  if (start < 0) return new Map();
  const body = css.slice(css.indexOf('{', start) + 1, css.indexOf('}', start));
  const found = body.replace(/\/\*[\s\S]*?\*\//g, '').matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g);
  return new Map([...found].map(([, name, value]) => [name, value.trim()]));
}

const isPlain = (value) => /^(#[0-9a-f]{3,8}|rgba?\([^()]*\))$/i.test(value);

/** Turns a theme of the website into short names: --bg, --panel, --accent… for light, and the same names for dark. */
function readTheme(slug, base, baseDark, own) {
  const all = new Map([...base, ...own]);
  const light = new Map();
  const dark = new Map();
  for (const [name, value] of all) {
    if (name.startsWith('--color-app-dark-')) dark.set(`--${name.slice(17)}`, value);
    else if (name.startsWith('--color-app-')) light.set(`--${name.slice(12)}`, value);
    else if (name.startsWith('--radius-') || name === '--font-sans') light.set(name, value);
    else if (name.startsWith('--code-') && isPlain(value)) light.set(name, value);
  }
  for (const [name, value] of baseDark) if (name.startsWith('--code-') && isPlain(value)) dark.set(name, value);
  if (!light.has('--bg') || !dark.has('--bg') || !light.has('--accent') || !dark.has('--accent')) {
    throw new Error(`Theme ${slug} has no colours: did resources/themes change?`);
  }
  // Some themes have panels in the colour of the page. There, frames and wells need a colour of their own.
  for (const colours of [light, dark]) {
    const flat = colours.get('--bg').toLowerCase() === colours.get('--panel').toLowerCase();
    colours.set('--well', colours.get(flat ? '--panel-elevated' : '--bg'));
    colours.set('--raised', colours.get(flat ? '--panel-elevated' : '--panel'));
    colours.set('--edge', flat ? colours.get('--border') : 'transparent');
  }
  const rule = (selector, values) =>
    `${selector} {\n${[...values].map(([name, value]) => `  ${name}: ${value};`).join('\n')}\n}\n`;
  return rule(`[data-theme='${slug}']`, light) + rule(`[data-theme='${slug}'][data-look='dark']`, dark);
}

async function themes() {
  const read = (slug) => readFile(path.join(site, 'themes', `${slug}.css`), 'utf8');
  const modern = await read('modern');
  // The colours of the first theme are the defaults of the stylesheet itself
  const defaults = declarations(await readFile(path.join(site, 'main.css'), 'utf8'), '@theme');
  const base = new Map([...defaults, ...declarations(modern, '.modern')]);
  const baseDark = declarations(modern, '.modern .dark');
  let css = '/* Made by scripts/vendor.mjs from resources/themes. Do not edit. */\n';
  for (const slug of THEMES) {
    const own = slug === 'modern' ? new Map() : declarations(await read(slug), `.modern[data-theme='${slug}']`);
    css += readTheme(slug, base, baseDark, own);
  }
  await writeFile(path.join(vendor, 'themes.css'), css);
}

/** The two halves of the logo as text: four letters, and the A that is the raised finger. The page colours them. */
async function logo() {
  const svg = await readFile(path.join(site, 'logo', 'logo.svg'), 'utf8');
  const [letters, finger, ...rest] = [...svg.matchAll(/<path[^>]* d="([^"]+)"/g)].map((match) => match[1]);
  const box = svg.match(/viewBox="([^"]+)"/)?.[1];
  if (!box || !letters || !finger || rest.length) throw new Error('resources/logo/logo.svg has changed');
  const lines = Object.entries({ box, letters, finger }).map(([name, value]) => `export const ${name} = '${value}';\n`);
  await writeFile(path.join(vendor, 'logo.js'), lines.join(''));
}

await rm(vendor, { recursive: true, force: true });
await mkdir(vendor, { recursive: true });

const monaco = path.join(modules, 'monaco-editor', 'min', 'vs');
await copy(path.join(monaco, 'loader.js'), 'vs/loader.js');
await copy(path.join(monaco, 'editor'), 'vs/editor');
await copy(path.join(monaco, 'base'), 'vs/base');
for (const language of LANGUAGES) {
  await copy(path.join(monaco, 'basic-languages', language), `vs/basic-languages/${language}`);
}

const katex = path.join(modules, 'katex', 'dist');
await copy(path.join(katex, 'katex.min.js'), 'katex/katex.min.js');
// Every browser this runs in reads woff2
const katexCss = await readFile(path.join(katex, 'katex.min.css'), 'utf8');
await writeFile(
  path.join(vendor, 'katex', 'katex.min.css'),
  katexCss.replace(/,url\([^)]*\.(?:woff|ttf)\) format\("(?:woff|truetype)"\)/g, ''),
);
await cp(path.join(katex, 'fonts'), path.join(vendor, 'katex', 'fonts'), {
  recursive: true,
  filter: (file) => !/\.(woff|ttf)$/.test(file),
});

await copy(path.join(site, 'fonts.css'), 'fonts.css');
await copy(path.join(site, 'fonts'), 'fonts');
await logo();
await themes();

for (const [name, file] of [['monaco-editor', 'LICENSE'], ['monaco-editor', 'ThirdPartyNotices.txt'], ['katex', 'LICENSE']]) {
  await copy(path.join(modules, name, file), `licenses/${name}-${file}`);
}
console.log('ui/vendor is ready');
