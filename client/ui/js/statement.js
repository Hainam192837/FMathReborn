/**
 * Draws a problem statement. It was written by whoever set the problem, so nothing of it is trusted: the page is built
 * again from the tags and attributes named here, and everything else is left behind.
 */

import { copyText, h, iconButton, toast } from './dom.js';
import { native } from './native.js';

const KEPT = new Set(
  ('p div span br hr h1 h2 h3 h4 h5 h6 strong b em i u s sub sup code pre blockquote ul ol li table caption thead tbody ' +
    'tfoot tr th td center details summary dl dt dd figure figcaption mark kbd small del ins q cite abbr').split(' '),
);
/** Gone together with what is inside them. */
const DROPPED = new Set(
  ('script style template noscript title head meta link base form input button select textarea svg math audio video ' +
    'canvas dialog frameset frame applet').split(' '),
);
const FRAMES = new Set(['iframe', 'embed', 'object']);
const NUMBERS = { td: ['colspan', 'rowspan'], th: ['colspan', 'rowspan'], ol: ['start'], img: ['width', 'height'] };

function webAddress(text) {
  try {
    const address = new URL(text);
    return ['https:', 'http:'].includes(address.protocol) ? address.href : null;
  } catch {
    return null;
  }
}

export function link(address, ...content) {
  const open = (event) => {
    event.preventDefault();
    native.openLink(address).catch(() => toast('Không mở được liên kết này.', 'bad'));
  };
  return h('a', { href: address, title: address, onclick: open, onauxclick: open }, ...content);
}

function formula(text) {
  const match = text.trim().match(/^\\([([])([\s\S]*)\\[)\]]$/);
  const node = h('span', { class: match?.[1] === '[' ? 'formula formula-block' : 'formula' });
  try {
    window.katex.render(match ? match[2] : text, node, {
      displayMode: match?.[1] === '[',
      throwOnError: false,
      strict: false,
      trust: false,
      maxSize: 40,
      maxExpand: 1000,
    });
  } catch {
    node.textContent = text;
  }
  return node;
}

function codeBlock(source) {
  const text = source.textContent.replace(/\n$/, '');
  return h(
    'div',
    { class: 'code-block' },
    h('pre', {}, text),
    iconButton('copy', 'Chép', { onclick: () => copyText(`${text}\n`) }),
  );
}

function picture(source) {
  const address = webAddress(source.getAttribute('src'));
  if (!address) return null;
  const image = h('img', { src: address, alt: source.getAttribute('alt') ?? '', loading: 'lazy', referrerpolicy: 'no-referrer' });
  image.addEventListener('error', () => image.replaceWith(h('span', { class: 'no-picture' }, image.alt || 'Không tải được ảnh')));
  return image;
}

function copyNumbers(source, node) {
  for (const name of NUMBERS[source.localName] ?? []) {
    const value = source.getAttribute(name);
    if (/^\d{1,4}$/.test(value ?? '')) node.setAttribute(name, value);
  }
}

function draw(source, target, depth = 0) {
  if (depth > 60) return;
  for (const child of source.childNodes) {
    if (child.nodeType === Node.TEXT_NODE) {
      target.append(child.data);
      continue;
    }
    if (child.nodeType !== Node.ELEMENT_NODE || DROPPED.has(child.localName)) continue;
    const tag = child.localName;
    let node = null;
    if (child.classList.contains('arithmatex')) {
      target.append(formula(child.textContent));
      continue;
    } else if (tag === 'pre') {
      target.append(codeBlock(child));
      continue;
    } else if (tag === 'img') {
      node = picture(child);
      if (node) {
        copyNumbers(child, node);
        target.append(node);
      }
      continue;
    } else if (FRAMES.has(tag)) {
      const address = webAddress(child.getAttribute('src') ?? child.getAttribute('data'));
      if (address) target.append(h('p', {}, link(address, 'Mở tài liệu kèm theo trong trình duyệt')));
      continue;
    } else if (tag === 'a') {
      const address = webAddress(child.getAttribute('href'));
      node = address ? link(address) : h('span');
    } else if (tag === 'table') {
      node = h('table');
      target.append(h('div', { class: 'table-scroll' }, node));
      draw(child, node, depth + 1);
      continue;
    } else if (KEPT.has(tag)) {
      node = h(tag);
      copyNumbers(child, node);
      const align = child.style.textAlign || child.getAttribute('align');
      if (['center', 'right'].includes(align)) node.classList.add(`align-${align}`);
    }
    // An unknown tag goes, what is inside it stays
    draw(child, node ?? target, depth + 1);
    if (node) target.append(node);
  }
}

/** Keeps the marks around a formula, as in "(n ≤ 5).", on the line of the formula. */
function holdMarks(statement) {
  const mark = (text) => h('span', { class: 'formula__mark' }, text);
  for (const node of statement.querySelectorAll('.formula:not(.formula-block)')) {
    const parts = node.querySelectorAll('.katex-html > .katex-base');
    if (!parts.length) continue;
    const { previousSibling: before, nextSibling: after } = node;
    const opening = before?.nodeType === Node.TEXT_NODE ? before.data.match(/[([“"]+$/)?.[0] : null;
    const closing = after?.nodeType === Node.TEXT_NODE ? after.data.match(/^[).,;:!?\]”"]+/)?.[0] : null;
    if (opening) {
      before.data = before.data.slice(0, -opening.length);
      parts[0].prepend(mark(opening));
    }
    if (closing) {
      after.data = after.data.slice(closing.length);
      parts[parts.length - 1].append(mark(closing));
    }
  }
}

export function drawStatement(html) {
  const target = h('div', { class: 'statement' });
  // Documents made this way run no scripts and load nothing
  draw(new DOMParser().parseFromString(html, 'text/html').body, target);
  holdMarks(target);
  return target;
}
