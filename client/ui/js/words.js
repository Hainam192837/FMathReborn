/** Everything the program says: numbers and dates as Vietnamese write them, and a sentence for every error. */

export const RESULTS = {
  AC: 'Đúng',
  WA: 'Sai kết quả',
  TLE: 'Quá thời gian',
  MLE: 'Quá bộ nhớ',
  OLE: 'In ra quá nhiều',
  IR: 'Kết thúc bất thường',
  RTE: 'Lỗi khi chạy',
  CE: 'Lỗi biên dịch',
  IE: 'Máy chấm gặp lỗi',
  SC: 'Không chấm',
  AB: 'Đã hủy',
};

export const resultName = (code) => (RESULTS[code] ? `${RESULTS[code]} (${code})` : code);

const plain = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 });
const points = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 3 });
const whole = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 });
const thousandths = new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 3, maximumFractionDigits: 3 });
const tenths = new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

export const number = (value) => plain.format(value);
/** Points in a contest, where three decimals decide who is ahead. */
export const score = (value) => points.format(value);
export const count = (value) => whole.format(value);
export const percent = (value) => `${tenths.format(value)}%`;
export const seconds = (value) => (value === null || value === undefined ? '' : `${thousandths.format(value)} s`);
/** From kilobytes. */
export const memory = (value) => (value ? `${tenths.format(value / 1024)} MB` : '');
export const limitTime = (value) => `${plain.format(value)} giây`;
export const limitMemory = (value) => `${plain.format(Math.round(value / 1024))} MB`;

const ago = new Intl.RelativeTimeFormat('vi', { numeric: 'auto' });
const day = new Intl.DateTimeFormat('vi-VN', { day: 'numeric', month: 'numeric', year: 'numeric' });
const moment = new Intl.DateTimeFormat('vi-VN', { hour: '2-digit', minute: '2-digit', weekday: 'long', day: 'numeric', month: 'numeric' });
const time = new Intl.DateTimeFormat('vi-VN', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
const month = new Intl.DateTimeFormat('vi-VN', { month: 'numeric', year: 'numeric' });

export function since(date) {
  const passed = (new Date(date) - Date.now()) / 1000;
  const size = Math.abs(passed);
  if (size < 45) return 'vừa xong';
  if (size < 3600) return ago.format(Math.round(passed / 60), 'minute');
  if (size < 86400) return ago.format(Math.round(passed / 3600), 'hour');
  if (size < 86400 * 7) return ago.format(Math.round(passed / 86400), 'day');
  return day.format(new Date(date));
}

export const onDay = (date) => day.format(new Date(date));
export const atMoment = (date) => moment.format(new Date(date));
export const atClock = (date) => time.format(new Date(date));
export const inMonth = (date) => month.format(new Date(date));

/** 3725 → "1:02:05". Without hours: "02:05", or "0:02:05" when every row should look the same. */
export function clock(total, withHours = false) {
  const left = Math.max(0, Math.floor(total));
  const two = (value) => String(value).padStart(2, '0');
  const [hours, minutes] = [Math.floor(left / 3600), Math.floor(left / 60) % 60];
  return hours || withHours ? `${hours}:${two(minutes)}:${two(left % 60)}` : `${two(minutes)}:${two(left % 60)}`;
}

/** 5400 → "1 giờ 30 phút" */
export function duration(total) {
  const minutes = Math.round(total / 60);
  const parts = [[Math.floor(minutes / 1440), 'ngày'], [Math.floor(minutes / 60) % 24, 'giờ'], [minutes % 60, 'phút']];
  return parts.filter(([value]) => value).slice(0, 2).map(([value, unit]) => `${value} ${unit}`).join(' ') || 'dưới 1 phút';
}

/** How long until, in the largest units: "2 ngày 3 giờ". */
export const until = (date, now = Date.now()) => duration((new Date(date) - now) / 1000);

const SENTENCES = {
  offline: 'Không kết nối được tới FMath. Kiểm tra lại mạng.',
  timeout: 'FMath trả lời quá chậm. Thử lại sau ít phút.',
  certificate: 'Kết nối không an toàn. Kiểm tra ngày giờ của máy đã đúng chưa.',
  not_fmath: 'Mạng này chặn FMath, hoặc đòi đăng nhập Wi-Fi trước.',
  maintenance: 'FMath đang bảo trì. Thử lại sau ít phút.',
  too_fast: 'Thao tác nhanh quá. Chờ vài giây rồi thử lại.',
  wrong_password: 'Sai tên đăng nhập hoặc mật khẩu.',
  signed_out: 'Phiên đăng nhập đã hết hạn. Hãy đăng nhập lại.',

  empty_source: 'Chưa có code để nộp.',
  source_too_long: ({ limit }) => `Code dài quá ${count(limit)} ký tự.`,
  language: 'Bài này không chấm được ngôn ngữ đang chọn.',
  fastio: 'Cuộc thi này bắt buộc có ios::sync_with_stdio(false) trong code C++.',
  forbidden_word: ({ word }) => `Cuộc thi này cấm dùng “${word}”.`,
  queue_full: 'Bài nộp trước chưa chấm xong. Chờ một chút rồi nộp lại.',
  not_started: 'Cuộc thi chưa bắt đầu nên chưa nộp được.',
  locked: ({ needed }) => `Phải giải được ${needed} bài khác thì bài này mới mở.`,
  no_submissions_left: 'Bạn đã dùng hết lượt nộp cho bài này.',
  read_only: 'Bài này chỉ để đọc, chưa nhận bài nộp.',
  banned: 'Bạn không được phép làm việc này.',

  join_first: 'Vào cuộc thi rồi mới xem được đề.',
  not_open: 'Cuộc thi chưa mở.',
  in_contest: ({ name }) => `Bạn đang ở trong cuộc thi “${name}”. Rời cuộc thi thì mới mở được bài luyện tập.`,
  in_other_contest: ({ name }) => `Bạn đang ở trong cuộc thi “${name}”. Rời cuộc thi đó trước.`,
  not_in_contest: 'Bạn không còn ở trong cuộc thi này.',
  access_code: 'Mã tham gia không đúng.',
  forbidden_leave: 'Cuộc thi này không cho rời giữa chừng.',
  private: 'Cuộc thi này chỉ dành cho người được mời.',
  ranking_hidden: 'Bảng xếp hạng đang được giấu.',

  no_problem: 'Không tìm thấy bài này.',
  no_contest: 'Không tìm thấy cuộc thi này.',
  no_submission: 'Không tìm thấy bài nộp này.',
};

export function explain(failure) {
  const sentence = SENTENCES[failure?.code];
  if (typeof sentence === 'function') return sentence(failure);
  if (sentence) return sentence;
  const detail = failure?.detail || failure?.message || (typeof failure === 'string' ? failure : '');
  return detail ? `Có lỗi: ${detail}` : 'Có lỗi không rõ. Thử lại sau ít phút.';
}

/** Why the network is to blame, not the person: then an older copy of the page is better than nothing. */
export const isOffline = (failure) =>
  ['offline', 'timeout', 'certificate', 'not_fmath', 'maintenance'].includes(failure?.code);

const CAUSES = {
  bad_address: 'Đọc hoặc ghi ngoài vùng nhớ. Thường do chỉ số mảng sai, con trỏ sai hoặc đệ quy quá sâu.',
  arithmetic: 'Chia cho 0 hoặc tính toán không hợp lệ.',
  stack_overflow: 'Tràn ngăn xếp. Thường do đệ quy quá sâu hoặc mảng quá lớn khai báo trong hàm.',
  aborted: 'Chương trình tự dừng vì lỗi, ví dụ assert sai hoặc lỗi không được bắt.',
  missing_library: 'Thiếu thư viện để chạy. Hãy chọn lại trình biên dịch trong phần Cài đặt.',
};

/** What happened to a program that ran on this computer. */
export function explainRun(report, limits) {
  switch (report.end) {
    case 'time':
      return report.correct
        ? `Đúng, nhưng chạy ${seconds(report.time)}, quá giới hạn ${limitTime(limits.time)}.`
        : `Quá giới hạn ${limitTime(limits.time)}.`;
    case 'memory':
      return `Quá giới hạn ${limitMemory(limits.memory)}.`;
    case 'output':
      return 'In ra quá nhiều. Có thể vòng lặp không dừng.';
    case 'stopped':
      return 'Đã dừng.';
    case 'crashed':
      return CAUSES[report.cause] ?? (report.errors ? 'Chương trình dừng vì lỗi.' : `Chương trình kết thúc với mã ${report.code}, đáng lẽ là 0.`);
    default:
      return '';
  }
}

export const TOOL_NAMES = {
  cpp: 'C++',
  c: 'C',
  python: 'Python 3',
  pypy: 'PyPy 3',
  pascal: 'Pascal',
  java: 'Java',
  go: 'Go',
  rust: 'Rust',
};

/** What to do when a compiler is missing. */
export function howToInstall(kind, system) {
  const packages = { cpp: 'g++', c: 'gcc', python: 'python3', pypy: 'pypy3', pascal: 'fpc', java: 'default-jdk', go: 'golang-go', rust: 'rustc' };
  if (system === 'linux') return { text: 'Mở Terminal, chạy lệnh này rồi bấm Tìm lại:', command: `sudo apt install ${packages[kind]}` };
  if (system === 'macos' && ['cpp', 'c', 'python'].includes(kind)) return { text: 'Mở Terminal, chạy lệnh này, cài xong thì bấm Tìm lại:', command: 'xcode-select --install' };
  const pages = {
    cpp: ['Code::Blocks, bản có chữ mingw-setup', 'https://www.codeblocks.org/downloads/binaries/'],
    c: ['Code::Blocks, bản có chữ mingw-setup', 'https://www.codeblocks.org/downloads/binaries/'],
    python: ['Python 3', 'https://www.python.org/downloads/'],
    pypy: ['PyPy 3', 'https://pypy.org/download.html'],
    pascal: ['Free Pascal', 'https://www.freepascal.org/download.html'],
    java: ['Java', 'https://adoptium.net/'],
    go: ['Go', 'https://go.dev/dl/'],
    rust: ['Rust', 'https://www.rust-lang.org/tools/install'],
  };
  const [name, link] = pages[kind];
  return { text: `Cài ${name}, rồi bấm Tìm lại.`, link };
}
