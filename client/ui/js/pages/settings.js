import { ask, button, copyText, fill, h, icon, segments, select, toast } from '../dom.js';
import { native } from '../native.js';
import { forgetTrail, go } from '../router.js';
import { app, applyLook, bus, change, languages } from '../state.js';
import { link } from '../statement.js';
import { howToInstall, TOOL_NAMES } from '../words.js';
import { title } from './parts.js';

const line = (label, control, note = null) =>
  h('div', { class: 'setting' }, h('div', {}, h('strong', {}, label), note && h('small', {}, note)), control);

export default async function settings(place) {
  const editorChanged = (changes) => {
    change(changes);
    bus.dispatchEvent(new Event('editor'));
  };
  const tools = h('div', { class: 'sheet' }, h('div', { class: 'loading' }, 'Đang tìm trình biên dịch…'));

  async function logout() {
    if (!(await ask({ title: 'Đăng xuất?', text: 'Code nháp vẫn nằm trên máy này, đăng nhập lại là thấy.', yes: 'Đăng xuất' }))) return;
    await native.logout().catch(() => {});
    app.username = null;
    app.start = null;
    forgetTrail();
    go('login');
  }

  const optionField = (kind) => {
    const field = h('input', { value: app.settings.options[kind] ?? '', spellcheck: 'false', class: 'mono', onchange: () => change({ options: { ...app.settings.options, [kind]: field.value.trim() } }) });
    return field;
  };

  place.append(
    title('Cài đặt'),
    h('section', { class: 'group' }, h('h2', {}, 'Giao diện'), h('div', { class: 'sheet' },
      line('Sáng hay tối', segments('Sáng hay tối', [['system', 'Theo máy'], ['light', 'Sáng'], ['dark', 'Tối']], app.settings.look, (look) => { change({ look }); applyLook(); }),
        'Bộ màu đi theo theme đang dùng trên website.'))),
    h('section', { class: 'group' }, h('h2', {}, 'Viết code'), h('div', { class: 'sheet' },
      line('Cỡ chữ', select('Cỡ chữ', [12, 13, 14, 15, 16, 18, 20, 22, 24].map((size) => [size, `${size}`]), app.settings.fontSize, (size) => editorChanged({ fontSize: Number(size) }))),
      line('Độ rộng tab', select('Độ rộng tab', [2, 4, 8].map((size) => [size, `${size} dấu cách`]), app.settings.tabSize, (size) => editorChanged({ tabSize: Number(size) }))),
      line('Ngôn ngữ mặc định', select('Ngôn ngữ mặc định', languages().map(({ key, name }) => [key, name]), app.settings.language ?? app.start?.default_language ?? 'CPP17', (language) => change({ language }))),
      line('Tùy chọn biên dịch C++', optionField('cpp'), 'Thêm vào lệnh g++ khi chạy thử trên máy.'),
      line('Tùy chọn biên dịch C', optionField('c')))),
    h('section', { class: 'group' },
      h('div', { class: 'heading' }, h('h2', {}, 'Trình biên dịch trên máy này'), button('Tìm lại', { onclick: () => drawTools(tools, true) }, 'again')),
      h('p', { class: 'group__note' }, 'Chỉ cần khi chạy thử trên máy. Nộp bài thì máy chấm của FMath tự biên dịch.'), tools),
    app.username && h('section', { class: 'group' }, h('h2', {}, 'Tài khoản'), h('div', { class: 'sheet' },
      line(app.username, button('Đăng xuất', { onclick: logout }, 'leave'), link(`${app.server}/user/${encodeURIComponent(app.username)}`, 'Mở trang cá nhân trên web')))),
    h('p', { class: 'about' }, `FMath Code ${app.version}. Dùng trình soạn code Monaco (Microsoft, giấy phép MIT) và KaTeX (Khan Academy, giấy phép MIT). `,
      link('https://github.com/Hainam192837/FMathReborn', 'Mã nguồn trên GitHub')),
  );
  await drawTools(tools, false);
}

async function drawTools(place, again) {
  if (again) fill(place, h('div', { class: 'loading' }, 'Đang tìm trình biên dịch…'));
  const found = new Map((await native.findTools(again)).map((tool) => [tool.kind, tool]));

  async function choose(kind) {
    try {
      const worked = await native.chooseTool(kind);
      if (worked === false) toast('File này không phải trình biên dịch đó, hoặc không chạy được.', 'bad');
      if (worked) await drawTools(place, false);
    } catch (error) {
      toast(String(error), 'bad');
    }
  }
  const forget = async (kind) => {
    await native.forgetTool(kind);
    await drawTools(place, false);
  };

  fill(place, Object.entries(TOOL_NAMES).map(([kind, name]) => {
    const tool = found.get(kind);
    const actions = h('div', { class: 'setting__actions' },
      tool?.chosen && button('Dùng bản tự tìm', { kind: 'quiet', onclick: () => forget(kind) }),
      button(tool ? 'Chọn bản khác' : 'Chọn file', { onclick: () => choose(kind) }));
    if (tool) return line(h('span', {}, icon('check', 16), name), actions, `${tool.version} (${tool.path})`);
    return line(name, actions, missingTool(kind));
  }));
}

/** How to get a compiler, with the command or the page at hand. */
export function missingTool(kind) {
  const { text, command, link: address } = howToInstall(kind, app.system);
  return h('span', {}, `Chưa có. ${text} `,
    command && h('button', { type: 'button', class: 'command', title: 'Chép lệnh', onclick: () => copyText(command, 'Đã chép lệnh') }, command, icon('copy', 14)),
    address && link(address, 'Mở trang tải'));
}
