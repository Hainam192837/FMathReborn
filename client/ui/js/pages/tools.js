import { button, copyText, fill, h, segments } from '../dom.js';
import { go } from '../router.js';
import { drawBoard } from './tools/board.js';
import { drawGraph } from './tools/graph.js';
import { drawNumbers } from './tools/numbers.js';
import { title } from './parts.js';

const TOOLS = [
  ['numbers', 'Số học', drawNumbers],
  ['graph', 'Vẽ đồ thị', drawGraph],
  ['board', 'Bảng nháp', drawBoard],
  ['ascii', 'Bảng ASCII', drawAscii],
];
let last = 'numbers';

export default function tools(place) {
  const body = h('div', { class: 'tool' });
  let leave;
  const open = (name) => {
    leave?.();
    last = name;
    fill(body);
    leave = TOOLS.find(([key]) => key === name)[2](body);
  };
  place.append(
    title('Công cụ', button('Viết code nháp', { kind: 'main', onclick: () => go('workspace', {}) }, 'file')),
    segments('Công cụ', TOOLS.map(([key, label]) => [key, label]), last, open),
    body,
  );
  open(last);
  return () => leave?.();
}

const CONTROLS = [[0, 'kết thúc chuỗi, \\0'], [9, 'tab, \\t'], [10, 'xuống dòng, \\n'], [13, 'về đầu dòng, \\r'], [27, 'Esc'], [32, 'dấu cách']];

function drawAscii(place) {
  const codes = Array.from({ length: 94 }, (_, index) => index + 33);
  place.append(
    h('div', { class: 'sheet sheet-pad' },
      h('p', {}, 'Bấm vào một ô để chép ký tự. Chữ thường lớn hơn chữ hoa tương ứng 32, và ký tự số ‘0’ là 48.'),
      h('div', { class: 'ascii' }, codes.map((code) => {
        const letter = String.fromCharCode(code);
        const kind = /\d/.test(letter) ? 'digit' : /[a-z]/i.test(letter) ? 'letter' : 'sign';
        return h('button', { type: 'button', class: `ascii__cell ascii__cell-${kind}`, onclick: () => copyText(letter, `Đã chép ${letter}`) }, h('strong', {}, letter), h('span', {}, code));
      })),
      h('dl', { class: 'ascii__rest' }, CONTROLS.map(([code, name]) => h('div', {}, h('dt', {}, code), h('dd', {}, name))))),
  );
}

