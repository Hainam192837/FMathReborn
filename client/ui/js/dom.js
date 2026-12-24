/** Small helpers to build the page. Text always goes in as text, never as HTML. */

const SVG = 'http://www.w3.org/2000/svg';

function append(node, children) {
  for (const child of children.flat(3)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : String(child));
  }
}

function assign(node, props) {
  for (const [name, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (name.startsWith('on')) node.addEventListener(name.slice(2), value);
    else if (name === 'style') for (const [key, part] of Object.entries(value)) node.style.setProperty(key, part);
    else if (name === 'data') Object.assign(node.dataset, value);
    else if (name === 'value') node.value = value;
    else node.setAttribute(name, value === true ? '' : value);
  }
}

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  assign(node, props);
  append(node, children);
  return node;
}

export function svg(tag, props = {}, ...children) {
  const node = document.createElementNS(SVG, tag);
  assign(node, props);
  append(node, children);
  return node;
}

export function fill(node, ...children) {
  node.replaceChildren();
  append(node, children);
  return node;
}

/** Icons are drawn on a 20 × 20 grid with one line width, like the ones on the website. */
const ICONS = {
  back: 'M12 4.5 6.5 10l5.5 5.5',
  next: 'M8 4.5 13.5 10 8 15.5',
  down: 'M5 7.5 10 12.5 15 7.5',
  play: 'M6.5 4.2v11.6L15.8 10z',
  stop: 'M5.5 5.5h9v9h-9z',
  send: 'M10 16V4.5M5 9.2l5-4.7 5 4.7',
  plus: 'M10 4.5v11M4.5 10h11',
  close: 'M5.5 5.5l9 9M14.5 5.5l-9 9',
  copy: 'M7.5 7.5h8v8h-8zM12.5 7.5v-3h-8v8h3',
  check: 'M4.5 10.5 8.2 14.2 15.5 6',
  search: 'M9 14.5a5.5 5.5 0 1 0 0-11 5.5 5.5 0 0 0 0 11zM13 13l3.8 3.8',
  open: 'M3.5 15.5v-11h4.6l1.8 2h6.6v9z',
  save: 'M4.5 4.5h8.6l2.4 2.4v8.6h-11zM7 4.5v3.6h5V4.5M7 15.5v-4h6v4',
  web: 'M8 5H4.5v10.5H15V12M11 4.5h4.5V9M15.2 4.8 9 11',
  again: 'M15.8 8.2A6.1 6.1 0 1 0 16 11M16 4.5v4h-4',
  gear: 'M3.5 6.5h5M13.5 6.5h3M3.5 13.5h3M11.5 13.5h5M11 8.7a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4zM9 15.7a2.2 2.2 0 1 0 0-4.4 2.2 2.2 0 0 0 0 4.4z',
  leave: 'M8.5 4.5h-4v11h4M8 10h8.5M13 6.5 16.5 10 13 13.5',
  clock: 'M10 16.5a6.5 6.5 0 1 0 0-13 6.5 6.5 0 0 0 0 13zM10 6.5V10l2.5 1.8',
  lock: 'M5.5 9h9v7h-9zM7.2 9V6.8a2.8 2.8 0 0 1 5.6 0V9',
  menu: 'M4.5 4h11a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 3 14.5v-9A1.5 1.5 0 0 1 4.5 4zM8 4v12',
  person: 'M10 9.5a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM4.5 16.5c.4-3 2.6-4.6 5.5-4.6s5.1 1.6 5.5 4.6',
  trophy: 'M6.5 4h7v4.2a3.5 3.5 0 0 1-7 0zM6.5 5.2H4.2c0 2.3.9 3.6 2.6 3.9M13.5 5.2h2.3c0 2.3-.9 3.6-2.6 3.9M10 11.7v2.6M7 16.2h6',
  undo: 'M7.5 5 4 8.5 7.5 12M4.5 8.5H12a3.5 3.5 0 0 1 0 7H9',
  bin: 'M4.5 6h11M8 6V4.5h4V6M6 6l.6 9.5h6.8L14 6',
  file: 'M5.5 3.5h6l3 3v10h-9zM11.5 3.5v3h3',
};

export function icon(name, size = 20) {
  return svg(
    'svg',
    { viewBox: '0 0 20 20', width: size, height: size, class: 'icon', 'aria-hidden': 'true' },
    svg('path', { d: ICONS[name] }),
  );
}

export function button(label, props = {}, iconName = null) {
  const { kind = 'plain', ...rest } = props;
  return h('button', { type: 'button', class: `btn btn-${kind}`, ...rest }, iconName && icon(iconName, 18), label);
}

export function iconButton(name, label, props = {}) {
  return h('button', { type: 'button', class: 'icon-btn', title: label, 'aria-label': label, ...props }, icon(name));
}

/** A row of choices of which one is on. `choices` is a list of [value, label]. */
export function segments(label, choices, current, change) {
  const group = h('div', { class: 'seg', role: 'group', 'aria-label': label });
  const draw = (value) => {
    for (const item of group.children) item.setAttribute('aria-pressed', String(item.dataset.value === String(value)));
  };
  for (const [value, text] of choices) {
    group.append(
      h('button', { type: 'button', data: { value }, onclick: () => { draw(value); change(value); } }, text),
    );
  }
  draw(current);
  return group;
}

export function select(label, choices, current, change, props = {}) {
  const list = h(
    'select',
    { 'aria-label': label, onchange: () => change(list.value), ...props },
    choices.map(([value, text]) => h('option', { value }, text)),
  );
  list.value = current;
  return h('span', { class: 'select' }, list, icon('down', 16));
}

const toasts = document.getElementById('toasts');

export function toast(message, kind = 'info') {
  const note = h('div', { class: `toast toast-${kind}` }, message);
  toasts.append(note);
  while (toasts.children.length > 3) toasts.firstChild.remove();
  setTimeout(() => note.remove(), kind === 'bad' ? 7000 : 3500);
}

/** Asks before something that is hard to undo. Resolves to true or false. */
export function ask({ title, text, yes, no = 'Thôi', danger = false }) {
  return new Promise((resolve) => {
    const box = h(
      'dialog',
      { class: 'dialog', onclose: () => { resolve(box.returnValue === 'yes'); box.remove(); } },
      h(
        'form',
        { method: 'dialog' },
        h('h2', {}, title),
        text && h('p', {}, text),
        h(
          'div',
          { class: 'dialog__actions' },
          h('button', { class: 'btn btn-plain', value: 'no' }, no),
          h('button', { class: `btn ${danger ? 'btn-danger' : 'btn-main'}`, value: 'yes' }, yes),
        ),
      ),
    );
    document.body.append(box);
    box.showModal();
    box.querySelector('[value=yes]').focus();
  });
}

/** Asks for one line of text. Resolves to null when the person changes their mind. */
export function askText({ title, text, label, yes, value = '', kind = 'text' }) {
  return new Promise((resolve) => {
    const field = h('input', { type: kind, value, autocomplete: 'off', spellcheck: 'false' });
    const box = h(
      'dialog',
      { class: 'dialog', onclose: () => { resolve(box.returnValue === 'yes' ? field.value : null); box.remove(); } },
      h(
        'form',
        { method: 'dialog' },
        h('h2', {}, title),
        text && h('p', {}, text),
        h('label', { class: 'field' }, h('span', {}, label), field),
        h(
          'div',
          { class: 'dialog__actions' },
          h('button', { class: 'btn btn-plain', value: 'no', formnovalidate: true, type: 'button', onclick: () => box.close('no') }, 'Thôi'),
          h('button', { class: 'btn btn-main', value: 'yes' }, yes),
        ),
      ),
    );
    document.body.append(box);
    box.showModal();
    field.focus();
    field.select();
  });
}

export async function copyText(text, what = 'Đã chép') {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // Some windows allow this only through a selection
    const area = h('textarea', { class: 'off-screen', value: text });
    document.body.append(area);
    area.select();
    document.execCommand('copy');
    area.remove();
  }
  toast(what);
}
