import { button, copyText, h } from '../dom.js';
import { createEditor, monacoLanguage } from '../editor.js';
import { native } from '../native.js';
import { back, go } from '../router.js';
import { get, language } from '../state.js';
import { since } from '../words.js';
import { show } from './parts.js';
import { testTable, verdict, watch } from './result.js';

export default async function submission(place, { id }) {
  let stop = () => {};
  let editor;

  await show(place, () => get(`/submissions/${id}`), async (data) => {
    const result = h('div');
    const tests = h('div');
    const update = (fresh) => {
      result.replaceChildren(verdict(fresh));
      const table = testTable(fresh);
      tests.replaceChildren(...(table ? [h('div', { class: 'heading' }, h('h2', {}, 'Từng test')), h('div', { class: 'sheet' }, table)] : []));
    };
    update(data);
    if (!data.graded && !data.delayed) stop = watch(id, update, () => {});

    const { name: languageName, extension } = language(data.language);
    const where = data.contest ? { contest: data.contest.key, order: data.contest.order } : { problem: data.problem };
    const code = h('div', { class: 'source' });
    place.append(
      h('header', { class: 'title' },
        h('div', {}, h('h1', {}, data.name), h('p', { class: 'title__note' }, `${data.contest ? `${data.contest.name}, nộp` : 'Nộp'} ${since(data.date)} bằng ${languageName}`)),
        button('Quay lại', { kind: 'quiet', onclick: () => back('submissions') }, 'back'),
        button('Sửa và nộp lại', { kind: 'main', onclick: () => go('workspace', { ...where, from: { id, language: data.language, source: data.source } }) })),
      result,
      h('div', { class: 'heading' }, h('h2', {}, 'Mã nguồn'),
        button('Chép', { onclick: () => copyText(data.source, 'Đã chép code') }, 'copy'),
        button('Lưu file', { onclick: () => native.saveSource(`${data.problem ?? data.name}.${extension}`, data.source) }, 'save')),
      code,
      tests,
    );
    const lines = data.source.split('\n').length;
    code.style.height = `${Math.min(Math.max(lines, 3) * 24 + 26, 620)}px`;
    const made = await createEditor(code, { readOnly: true, domReadOnly: true, scrollbar: { alwaysConsumeMouseWheel: false } });
    editor = made.editor;
    editor.setModel(made.monaco.editor.createModel(data.source, monacoLanguage(data.language)));
  });

  return () => {
    stop();
    editor?.getModel()?.dispose();
    editor?.dispose();
  };
}
