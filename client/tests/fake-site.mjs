/** A small stand-in for the website: answers like /api/v3 does, for one student, two problems and one exam with two more. */

import http from 'node:http';

export const STUDENT = { username: 'hocsinh', password: 'mat-khau-de-thu' };

const template = '#include <bits/stdc++.h>\r\n\r\nusing namespace std;\r\n\r\nint main() {\r\n    return 0;\r\n}\r\n';
const languages = [
  { key: 'CPPTHEMIS', name: 'C++ Themis', common_name: 'C++', extension: 'cpp', template },
  { key: 'CPP17', name: 'C++17', common_name: 'C++', extension: 'cpp', template },
  { key: 'PY3', name: 'Python 3', common_name: 'Python', extension: 'py', template: '' },
];

const statement = `<p>Cho hai số nguyên <span class="arithmatex">\\(a\\)</span> và <span class="arithmatex">\\(b\\)</span>. In ra tổng của chúng.</p>
<script>window.broken = true</script><p onclick="window.broken = true">Mỗi số không quá <span class="arithmatex">\\(10^9\\)</span>.</p><img src="x" onerror="window.broken = true">
<h2>Ví dụ</h2><div class="highlight"><pre><code>1 2\n</code></pre></div>`;

const samples = [{ input: '1 2\n', output: '3\n' }, { input: '1000000000 1000000000\n', output: '2000000000\n' }];
const problems = [['tong', 'Tổng hai số'], ['hieu', 'Hiệu hai số']].map(([code, name]) => ({
  code, name, group: 'Cơ bản', types: ['Nhập xuất'], points: 1, partial: false, ac_rate: 50, user_count: 3, state: 'new', score: null,
}));

const limits = { time_limit: 1, memory_limit: 262144 };
const body = { ...limits, io: { method: 'standard' }, one_answer: true, languages: languages.map(({ key }) => ({ key, ...limits })), statement, samples, can_submit: true };

export function fakeSite(port) {
  const state = { submissions: [], participation: null, closed: false, received: [] };
  const address = `http://127.0.0.1:${port}`;
  const now = Date.now();
  const time = (minutes) => new Date(now + minutes * 60000).toISOString();
  const exam = { key: 'kiemtra', name: 'Kiểm tra giữa kỳ', start: time(-10), end: time(110), time_limit: null, open: true, user_count: 1, rated: false, exam: true, needs_code: true };

  const user = () => ({ username: STUDENT.username, display_name: 'Học Sinh', rank: 'user', points: 0, performance_points: 0, problem_count: 0, rating: null, organization: null, contest: state.participation });
  const rounds = [1420, 1560, 1530, 1680].map((rating, index) => ({ key: `vong${index + 1}`, name: `Vòng ${index + 1}`, date: time(-60 * 24 * 30 * (5 - index)), rating, rank: index + 1 }));
  const profile = () => ({ ...user(), rating: 1680, avatar: '', about: '<p>Thích <strong>quy hoạch động</strong>.</p><script>window.broken = true</script>', organizations: ['Đội tuyển Tin'], contest_count: 4, ratings: rounds });
  const contestProblem = (order) => {
    const mine = state.submissions.filter((one) => one.contest?.order === order);
    const isSolved = mine.some((one) => one.asked > 2 && !one.source.includes('SAI'));
    return { order, label: `${order + 1}`, name: `Bài ${order + 1}`, points: 100, partial: true, ...limits, max_submissions: 5, submissions_left: 5 - mine.length, needed: 0, state: isSolved ? 'solved' : mine.length ? 'tried' : 'new', score: isSolved ? 100 : null };
  };

  /** Not graded the first time it is asked for, like at a real judge. */
  function submission(one) {
    one.asked += 1;
    const graded = one.asked > 2;
    const right = !one.source.includes('SAI');
    return {
      id: one.id, problem: one.problem, name: one.name, contest: one.contest, date: one.date, language: one.language, status: graded ? 'D' : 'G', result: graded ? (right ? 'AC' : 'WA') : null, graded, delayed: false,
      points: graded ? (right ? 1 : 0) : null, max_points: 1, time: 0.01, memory: 3000, user: STUDENT.username, pretest: false, message: '', batches: [], source: one.source,
      tests: graded ? [1, 2].map((number) => ({ number, batch: null, result: right ? 'AC' : 'WA', time: 0.005, memory: 3000, points: right ? 1 : 0, total: 1, feedback: '', output: '', note: '' })) : [],
    };
  }
  function submit(place, { language, source }) {
    const one = { id: state.submissions.length + 1, ...place, language, source, asked: 0, date: new Date().toISOString() };
    state.submissions.push(one);
    return one.id;
  }
  const list = (items) => ({ count: items.length, page: 1, pages: 1, items });
  const refuse = (status, code, more = {}) => ({ status, body: { detail: code, code, ...more } });

  function answer(method, path, query, data) {
    if (path === '/me') return user();
    if (path === '/client/me') return profile();
    if (path === '/auth/logout') return {};
    if (path === '/client/info') return { now: new Date().toISOString(), theme: 'cobalt', versions: { latest: '1.1.0', oldest: '1.0.0' } };
    if (path === '/client/start') return { now: new Date().toISOString(), theme: 'cobalt', user: user(), languages, default_language: 'CPP17', types: [{ id: 1, name: 'Nhập xuất', count: 2 }] };
    if (path === '/client/problems') return list(problems.filter((one) => one.name.toLowerCase().includes((query.get('search') ?? '').toLowerCase())));
    const [, code, action] = path.match(/^\/client\/problems\/(\w+)(\/submit)?$/) ?? [];
    const problem = problems.find((one) => one.code === code);
    if (code && !problem) return refuse(404, 'no_problem');
    if (code && state.participation) return refuse(403, 'in_contest', { contest: exam.key, name: exam.name });
    if (action) return { id: submit({ problem: code, name: problem.name, contest: null }, data) };
    if (code) return { ...problem, ...body, url: `${address}/problem/${code}` };
    if (path === '/client/submissions') {
      const wanted = state.submissions.filter((one) => !query.get('contest') || one.contest?.key === query.get('contest'));
      return list(wanted.reverse().map(submission));
    }
    const id = path.match(/^\/client\/submissions\/(\d+)$/)?.[1];
    if (id) return submission(state.submissions[id - 1]);
    if (path === '/client/contests') return { now: new Date().toISOString(), present: [{ ...exam, joined: Boolean(state.participation) }], past: list([]) };
    if (path === '/client/contests/kiemtra') {
      return { ...exam, joined: Boolean(state.participation), description: '<p>Làm bài nghiêm túc.</p>', participation: state.participation, can_join: !state.participation, ranking: true, full_ranking: true, delayed: false, fastio: false, forbidden_words: [], url: `${address}/contest/kiemtra`, problems: state.participation && [contestProblem(0), contestProblem(1)] };
    }
    if (path === '/client/contests/kiemtra/join') {
      if (data.access_code !== 'mo-cua') return refuse(403, 'access_code');
      state.participation = { key: exam.key, name: exam.name, start: exam.start, end: exam.end, virtual: 0, exam: true, can_leave: true };
      return { participation: state.participation };
    }
    if (path === '/client/contests/kiemtra/leave') {
      state.participation = null;
      return {};
    }
    const [, digit, send] = path.match(/^\/client\/contests\/kiemtra\/problems\/([01])(\/submit)?$/) ?? [];
    const order = Number(digit);
    if (send) {
      const place = { problem: null, name: `Bài ${order + 1}`, contest: { key: exam.key, name: exam.name, order } };
      return { id: submit(place, data), submissions_left: contestProblem(order).submissions_left };
    }
    if (digit) return { ...contestProblem(order), ...body, contest: { key: exam.key, name: exam.name }, participation: state.participation, url: address };
    if (path === '/client/contests/kiemtra/ranking') {
      const cell = (points, status, first) => ({ has_data: true, points, bonus: null, time: '00:12:40', status, pretest: false, penalty: first ? '2' : null, first });
      const row = (rank, username, name, points, one) => ({ rank, username, name, rating: 1200 + points, points, cumulative_time: 760, organization: null, is_disqualified: false, virtual: false, problem_cells: [one] });
      return {
        now: new Date().toISOString(), full: true, problems: [{ order: 0, label: '1', name: 'Bài 1', points: 100 }],
        rows: [row('1', STUDENT.username, 'Học Sinh', 100, cell('100', 'full-score', true)), row('2', 'bancunglop', 'Bạn Cùng Lớp', 40, cell('40', 'partial-score', false)), row('3', 'denmuon', 'Đến Muộn', 0, { has_data: false })],
      };
    }
    if (path === '/client/people') return { ...list([{ place: 1, ...user() }]), me: STUDENT.username };
    return refuse(404, 'unknown');
  }

  const server = http.createServer(async (request, response) => {
    let text = '';
    for await (const part of request) text += part;
    const data = text ? JSON.parse(text) : null;
    const { pathname, searchParams } = new URL(request.url, address);
    const path = pathname.replace(/^\/api\/v3/, '');
    state.received.push(`${request.method} ${path}`);
    const send = (status, value) => {
      response.writeHead(status, { 'Content-Type': 'application/json' });
      response.end(JSON.stringify(value));
    };
    const mayEnter = { '/auth/login': data?.username === STUDENT.username && data?.password === STUDENT.password, '/auth/refresh': data?.refresh_token === 'the-refresh' }[path];
    if (mayEnter === false) return send(401, { detail: 'wrong' });
    if (mayEnter) return send(200, { access_token: 'the-access', refresh_token: 'the-refresh', token_type: 'bearer', access_expires_in: 1800, refresh_expires_in: 604800 });
    if (path !== '/client/info' && request.headers.authorization !== 'Bearer the-access') return send(401, { detail: 'Unauthorized' });
    const value = answer(request.method, path, searchParams, data);
    return send(value.status && value.body ? value.status : 200, value.body && value.status ? value.body : value);
  });

  const open = () => new Promise((resolve, reject) => { server.once('error', reject); server.listen(port, '127.0.0.1', resolve); });
  const close = () => new Promise((resolve) => { server.close(resolve); server.closeAllConnections(); });
  return { state, address, open, close };
}
