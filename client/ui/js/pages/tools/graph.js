import { h, segments, svg } from '../../dom.js';

const [WIDTH, HEIGHT] = [760, 560];
const MOST = 200;

const typed = { edges: '7 8\n1 2\n1 3\n2 4\n3 4\n4 5\n5 6\n5 7\n6 7', directed: false };

/** Reads one edge a line: two names, and a weight if there is one. The first line may say how many there are. */
export function readGraph(text) {
  const lines = text.split('\n').map((line) => line.trim().split(/\s+/).filter(Boolean)).filter((line) => line.length);
  const [first, ...rest] = lines;
  const hasHeader = first && first.length <= 3 && first.every((word) => /^\d+$/.test(word)) && first.length > 1 && Number(first[1]) === rest.length;
  const names = new Set();
  if (hasHeader && Number(first[0]) <= MOST) for (let name = 1; name <= Number(first[0]); name += 1) names.add(String(name));
  const edges = [];
  for (const [from, to, weight = ''] of hasHeader ? rest : lines) {
    names.add(from);
    if (to === undefined) continue;
    names.add(to);
    edges.push({ from, to, weight });
  }
  // A graph that counts from 0 has no vertex n
  if (names.has('0') && hasHeader && !edges.some(({ from, to }) => [from, to].includes(first[0]))) names.delete(first[0]);
  return { names: [...names], edges };
}

/** Lets the vertices push each other away and the edges pull them together until they lie still. */
function settle(names, edges, points) {
  const ideal = Math.min(150, Math.sqrt((WIDTH * HEIGHT) / Math.max(names.length, 1)) * 0.72);
  names.forEach((name, index) => {
    const angle = (index / names.length) * Math.PI * 2;
    points.get(name) ?? points.set(name, { x: WIDTH / 2 + Math.cos(angle) * 190, y: HEIGHT / 2 + Math.sin(angle) * 190 });
  });
  const all = names.map((name) => points.get(name));
  for (let step = 0, heat = 40; step < 320; step += 1, heat *= 0.985) {
    const pushes = all.map(() => ({ x: 0, y: 0 }));
    for (let i = 0; i < all.length; i += 1) {
      for (let j = i + 1; j < all.length; j += 1) {
        const [dx, dy] = [all[i].x - all[j].x || 0.1, all[i].y - all[j].y || 0.1];
        const push = (ideal * ideal) / Math.max(dx * dx + dy * dy, 1);
        pushes[i].x += dx * push; pushes[i].y += dy * push;
        pushes[j].x -= dx * push; pushes[j].y -= dy * push;
      }
    }
    for (const { from, to } of edges) {
      if (from === to) continue;
      const [i, j] = [names.indexOf(from), names.indexOf(to)];
      const [dx, dy] = [all[i].x - all[j].x, all[i].y - all[j].y];
      const pull = Math.hypot(dx, dy) / ideal;
      pushes[i].x -= dx * pull; pushes[i].y -= dy * pull;
      pushes[j].x += dx * pull; pushes[j].y += dy * pull;
    }
    all.forEach((point, index) => {
      const { x, y } = pushes[index];
      const length = Math.hypot(x, y) || 1;
      const move = Math.min(length, heat);
      point.x = Math.min(WIDTH - 30, Math.max(30, point.x + (x / length) * move + (WIDTH / 2 - point.x) * 0.008));
      point.y = Math.min(HEIGHT - 30, Math.max(30, point.y + (y / length) * move + (HEIGHT / 2 - point.y) * 0.008));
    });
  }
}

export function drawGraph(place) {
  let points = new Map();
  const picture = svg('svg', { viewBox: `0 0 ${WIDTH} ${HEIGHT}`, class: 'graph', role: 'img', 'aria-label': 'Đồ thị' });
  const note = h('p', { class: 'graph__note', role: 'status' });
  let graph;

  function draw() {
    const { names, edges } = graph;
    const pairs = new Set(edges.map(({ from, to }) => `${from} ${to}`));
    const parts = edges.map(({ from, to, weight }) => {
      const [a, b] = [points.get(from), points.get(to)];
      if (from === to) {
        return [svg('circle', { cx: a.x + 15, cy: a.y - 15, r: 13, class: 'graph__edge' }), weight && svg('text', { x: a.x + 34, y: a.y - 24, class: 'graph__weight' }, weight)];
      }
      const length = Math.hypot(b.x - a.x, b.y - a.y) || 1;
      const [ux, uy] = [(b.x - a.x) / length, (b.y - a.y) / length];
      // Two edges between the same vertices, there and back, bend away from each other
      const bend = typed.directed && pairs.has(`${to} ${from}`) ? 22 : 0;
      const middle = { x: (a.x + b.x) / 2 - uy * bend, y: (a.y + b.y) / 2 + ux * bend };
      const [startX, startY, endX, endY] = [a.x + ux * 17, a.y + uy * 17, b.x - ux * (typed.directed ? 21 : 17), b.y - uy * (typed.directed ? 21 : 17)];
      return [
        svg('path', { d: `M${startX} ${startY}Q${middle.x} ${middle.y} ${endX} ${endY}`, class: 'graph__edge', 'marker-end': typed.directed ? 'url(#arrow)' : null }),
        weight && svg('text', { x: (a.x + b.x) / 2 - uy * (bend / 2 + 12), y: (a.y + b.y) / 2 + ux * (bend / 2 + 12), class: 'graph__weight' }, weight),
      ];
    });
    picture.replaceChildren(
      svg('defs', {}, svg('marker', { id: 'arrow', viewBox: '0 0 8 8', refX: 6, refY: 4, markerWidth: 7, markerHeight: 7, orient: 'auto-start-reverse' }, svg('path', { d: 'M0 0 8 4 0 8z', class: 'graph__arrow' }))),
      ...parts.flat().filter(Boolean),
      ...names.map((name) => svg('g', { class: 'graph__vertex', transform: `translate(${points.get(name).x} ${points.get(name).y})`, onpointerdown: (event) => drag(event, name) },
        svg('circle', { r: 17 }), svg('text', { 'font-size': name.length > 3 ? 10 : 14 }, name.slice(0, 6)))),
    );
  }

  function drag(event, name) {
    event.preventDefault();
    const point = points.get(name);
    const move = (now) => {
      const spot = new DOMPoint(now.clientX, now.clientY).matrixTransform(picture.getScreenCTM().inverse());
      point.x = Math.min(WIDTH - 18, Math.max(18, spot.x));
      point.y = Math.min(HEIGHT - 18, Math.max(18, spot.y));
      draw();
    };
    const end = () => {
      window.removeEventListener('pointermove', move);
      window.removeEventListener('pointerup', end);
    };
    window.addEventListener('pointermove', move);
    window.addEventListener('pointerup', end);
  }

  function read() {
    graph = readGraph(typed.edges);
    if (graph.names.length > MOST) {
      note.textContent = `Đồ thị này có ${graph.names.length} đỉnh. Chỉ vẽ được tới ${MOST} đỉnh.`;
      picture.replaceChildren();
      return;
    }
    note.textContent = graph.names.length ? `${graph.names.length} đỉnh, ${graph.edges.length} cạnh. Kéo đỉnh để sắp lại.` : '';
    points = new Map(graph.names.filter((name) => points.has(name)).map((name) => [name, points.get(name)]));
    settle(graph.names, graph.edges, points);
    draw();
  }

  let waiting;
  const field = h('textarea', {
    class: 'mono', spellcheck: 'false', value: typed.edges, 'aria-label': 'Các cạnh',
    oninput: () => { typed.edges = field.value; clearTimeout(waiting); waiting = setTimeout(read, 300); },
  });
  place.append(h('div', { class: 'sheet graph-tool' },
    h('div', { class: 'graph-tool__side' },
      h('p', {}, 'Mỗi dòng một cạnh: hai đỉnh, thêm trọng số nếu có. Dán nguyên dữ liệu vào của đề cũng được.'),
      field,
      segments('Loại đồ thị', [['no', 'Vô hướng'], ['yes', 'Có hướng']], typed.directed ? 'yes' : 'no', (value) => { typed.directed = value === 'yes'; draw(); })),
    h('div', { class: 'graph-tool__picture' }, picture, note)));
  read();
  return () => clearTimeout(waiting);
}
