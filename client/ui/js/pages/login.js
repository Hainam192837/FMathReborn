import { logo } from '../brand.js';
import { h, icon } from '../dom.js';
import { native } from '../native.js';
import { forgetTrail, go } from '../router.js';
import { app, currentContest, loadStart } from '../state.js';
import { link } from '../statement.js';
import { explain } from '../words.js';

export default function login(place) {
  const username = h('input', { name: 'username', autocomplete: 'username', autocapitalize: 'none', spellcheck: 'false', required: true });
  const password = h('input', { name: 'password', type: 'password', autocomplete: 'current-password', required: true });
  const remember = h('input', { type: 'checkbox', checked: true });
  const problem = h('p', { class: 'form__problem', role: 'alert' });
  const submit = h('button', { class: 'btn btn-main btn-large' }, 'Đăng nhập');

  async function enter(event) {
    event.preventDefault();
    problem.textContent = '';
    submit.disabled = true;
    submit.textContent = 'Đang đăng nhập…';
    try {
      app.username = await native.login(username.value, password.value, remember.checked);
      await loadStart();
      forgetTrail();
      const now = currentContest();
      await go(now ? 'contest' : 'problems', now ? { key: now.key } : {}, { replace: true });
    } catch (failure) {
      problem.textContent = explain(failure);
      if (failure?.code === 'wrong_password') password.select();
    } finally {
      submit.disabled = false;
      submit.textContent = 'Đăng nhập';
    }
  }

  place.append(
    h('div', { class: 'gate' }, h('p', { class: 'gate__words' }, 'Đọc đề, viết code, chạy thử và nộp bài trong một cửa sổ.'), logo('gate__hand')),
    h(
      'div',
      { class: 'gate__side' },
      h(
        'form',
        { class: 'form', onsubmit: enter },
        h('h1', {}, 'Đăng nhập'),
        h('p', { class: 'form__note' }, `Dùng tài khoản của bạn trên ${new URL(app.server).host}.`),
        h('label', { class: 'field' }, h('span', {}, 'Tên đăng nhập'), username),
        h('label', { class: 'field' }, h('span', {}, 'Mật khẩu'), password),
        h('label', { class: 'check' }, remember, h('span', {}, 'Nhớ tôi trên máy này')),
        problem,
        submit,
        h('p', { class: 'form__links' }, link(`${app.server}/accounts/register/`, 'Tạo tài khoản'), link(`${app.server}/accounts/password/reset/`, 'Quên mật khẩu')),
      ),
      h('button', { type: 'button', class: 'gate__skip', onclick: () => go('tools') }, 'Dùng công cụ không cần đăng nhập', icon('next', 16)),
    ),
  );
  username.focus();
}
