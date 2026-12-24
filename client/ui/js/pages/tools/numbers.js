import { copyText, h, iconButton } from '../../dom.js';
import { divisorCount, divisorSum, factorise, gcd, inverse, isPrime, lastPrime, lcm, nextPrime, power, readBase, totient } from '../../math.js';

const LARGEST = 10n ** 18n;
const superscript = (value) => [...String(value)].map((digit) => '⁰¹²³⁴⁵⁶⁷⁸⁹'[digit]).join('');
const grouped = (value) => String(value).replace(/\B(?=(\d{3})+$)/g, ' ');

const readNumber = (text) => (/^\s*-?\d{1,400}\s*$/.test(text) ? BigInt(text.trim()) : null);
const readNumbers = (text) => text.split(/[\s,;]+/).filter(Boolean).map(readNumber);

/** What was typed stays while the program is open. */
const typed = { list: '12 18 30', number: '360', a: '2', b: '1000000005', m: '1000000007', text: '255', from: '10', to: '2' };

const result = (label, value) =>
  h('div', { class: 'answer' }, h('dt', {}, label), h('dd', {}, h('output', {}, value), iconButton('copy', 'Chép', { onclick: () => copyText(String(value).replaceAll(' ', '')) })));
const problem = (text) => h('p', { class: 'answer__problem' }, text);

function calculator(name, fields, solve) {
  const answers = h('dl', { class: 'answers', 'aria-live': 'polite' });
  const update = () => answers.replaceChildren(...[solve(typed)].flat());
  const inputs = fields.map(([key, label, kind = '']) =>
    h('label', { class: `field ${kind}` }, h('span', {}, label), h('input', {
      value: typed[key], class: 'mono', spellcheck: 'false', autocomplete: 'off', inputmode: 'numeric',
      oninput: (event) => { typed[key] = event.target.value; update(); },
    })));
  update();
  return h('section', { class: 'sheet sheet-pad calculator' }, h('h2', {}, name), h('div', { class: 'fields' }, inputs), answers);
}

export function drawNumbers(place) {
  place.append(h('div', { class: 'calculators' },
    calculator('Phân tích ra thừa số', [['number', 'Số nguyên dương, tới 10¹⁸']], ({ number }) => {
      const n = readNumber(number);
      if (n === null || n < 1n || n > LARGEST) return problem('Nhập một số từ 1 đến 10¹⁸.');
      const factors = factorise(n);
      const last = lastPrime(n);
      return [
        result('Thừa số', factors.map(([prime, exponent]) => `${prime}${exponent > 1 ? superscript(exponent) : ''}`).join(' × ') || '1'),
        result('Số nguyên tố', isPrime(n) ? 'Phải' : 'Không phải'),
        result('Số ước', grouped(divisorCount(factors))),
        result('Tổng các ước', grouped(divisorSum(factors))),
        result('φ(n)', grouped(totient(factors))),
        result('Số nguyên tố kề trước', last === null ? 'Không có' : grouped(last)),
        result('Số nguyên tố kề sau', grouped(nextPrime(n))),
      ];
    }),
    h('div', { class: 'calculators__side' },
      calculator('ƯCLN và BCNN', [['list', 'Các số, cách nhau bằng dấu cách']], ({ list }) => {
        const values = readNumbers(list);
        if (values.length < 2 || values.includes(null)) return problem('Nhập ít nhất hai số nguyên.');
        return [result('Ước chung lớn nhất', grouped(values.reduce(gcd))), result('Bội chung nhỏ nhất', grouped(values.reduce(lcm)))];
      }),
      calculator('Lũy thừa theo mô-đun', [['a', 'a'], ['b', 'b'], ['m', 'm']], (values) => {
        const [a, b, m] = [values.a, values.b, values.m].map(readNumber);
        if ([a, b, m].includes(null) || b < 0n || m < 1n) return problem('Cần b không âm và m dương.');
        const back = inverse(a, m);
        return [result('aᵇ mod m', grouped(power(a, b, m))), result('Nghịch đảo của a theo m', back === null ? 'Không có' : grouped(back))];
      }),
      calculator('Đổi cơ số', [['text', 'Số'], ['from', 'Từ cơ số', 'field-short'], ['to', 'Sang cơ số', 'field-short']], ({ text, from, to }) => {
        const [source, target] = [Number(from), Number(to)];
        if (![source, target].every((base) => Number.isInteger(base) && base >= 2 && base <= 36)) return problem('Cơ số từ 2 đến 36.');
        const value = readBase(text, source);
        if (value === null) return problem(`Số này không viết được trong cơ số ${source}.`);
        return [result(`Cơ số ${target}`, value.toString(target)), ...(target === 10 || source === 10 ? [] : [result('Cơ số 10', value.toString(10))])];
      }))));
}
