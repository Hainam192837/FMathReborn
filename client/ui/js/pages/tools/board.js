import { button, h, segments } from '../../dom.js';
import { go } from '../../router.js';
import { bus } from '../../state.js';

/** Lines stay while the program is open. Each is {colour, width, points}. */
const lines = [];
const pen = { colour: '--text', width: 3 };
const COLOURS = [['--text', 'Đen'], ['--accent', 'Xanh'], ['--danger', 'Đỏ'], ['--success', 'Lục'], ['erase', 'Tẩy']];

export function drawBoard(place) {
  const canvas = h('canvas', { class: 'board' });
  const context = canvas.getContext('2d');

  function stroke({ colour, width, points }) {
    context.globalCompositeOperation = colour === 'erase' ? 'destination-out' : 'source-over';
    context.strokeStyle = colour === 'erase' ? '#000' : getComputedStyle(canvas).getPropertyValue(colour);
    context.lineWidth = width;
    context.lineCap = 'round';
    context.lineJoin = 'round';
    context.beginPath();
    context.moveTo(points[0].x, points[0].y);
    if (points.length === 1) context.lineTo(points[0].x + 0.1, points[0].y);
    for (let index = 1; index < points.length; index += 1) {
      const [last, now] = [points[index - 1], points[index]];
      context.quadraticCurveTo(last.x, last.y, (last.x + now.x) / 2, (last.y + now.y) / 2);
    }
    context.stroke();
  }

  function redraw() {
    const scale = window.devicePixelRatio || 1;
    canvas.width = canvas.clientWidth * scale;
    canvas.height = canvas.clientHeight * scale;
    context.scale(scale, scale);
    lines.forEach(stroke);
  }

  canvas.addEventListener('pointerdown', (event) => {
    if (event.button !== 0) return;
    canvas.setPointerCapture(event.pointerId);
    const line = { colour: pen.colour, width: pen.colour === 'erase' ? 28 : pen.width, points: [{ x: event.offsetX, y: event.offsetY }] };
    lines.push(line);
    redraw();
    const move = (now) => {
      line.points.push({ x: now.offsetX, y: now.offsetY });
      redraw();
    };
    const end = () => {
      canvas.removeEventListener('pointermove', move);
      canvas.removeEventListener('pointerup', end);
      canvas.removeEventListener('pointercancel', end);
    };
    canvas.addEventListener('pointermove', move);
    canvas.addEventListener('pointerup', end);
    canvas.addEventListener('pointercancel', end);
  });

  place.append(
    h('div', { class: 'bar' },
      segments('Bút', COLOURS, pen.colour, (colour) => { pen.colour = colour; }),
      segments('Nét', [[2, 'Mảnh'], [3, 'Vừa'], [7, 'Đậm']], pen.width, (width) => { pen.width = Number(width); }),
      h('span', { class: 'bar__space' }),
      button('Hoàn tác', { onclick: () => { lines.pop(); redraw(); } }, 'undo'),
      button('Xóa hết', { onclick: () => { lines.length = 0; redraw(); } }, 'bin'),
      button('Nháp bằng code', { onclick: () => go('workspace', {}) }, 'file')),
    h('div', { class: 'sheet' }, canvas),
  );
  const size = new ResizeObserver(redraw);
  size.observe(canvas);
  bus.addEventListener('look', redraw);
  return () => {
    size.disconnect();
    bus.removeEventListener('look', redraw);
  };
}
