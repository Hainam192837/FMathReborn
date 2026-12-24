/** Arithmetic for the calculator, on whole numbers of any size. */

const abs = (value) => (value < 0n ? -value : value);

export function gcd(a, b) {
  let [x, y] = [abs(a), abs(b)];
  while (y) [x, y] = [y, x % y];
  return x;
}

export const lcm = (a, b) => (a && b ? abs(a / gcd(a, b)) * abs(b) : 0n);

export function power(base, exponent, modulus) {
  let [result, square, rest] = [1n % modulus, ((base % modulus) + modulus) % modulus, exponent];
  while (rest > 0n) {
    if (rest & 1n) result = (result * square) % modulus;
    square = (square * square) % modulus;
    rest >>= 1n;
  }
  return result;
}

/** The x with a·x ≡ 1, or null when there is none. */
export function inverse(a, modulus) {
  let [r, next] = [((a % modulus) + modulus) % modulus, modulus];
  let [x, y] = [1n, 0n];
  while (next) {
    const times = r / next;
    [r, next] = [next, r - times * next];
    [x, y] = [y, x - times * y];
  }
  return r === 1n ? ((x % modulus) + modulus) % modulus : null;
}

const WITNESSES = [2n, 3n, 5n, 7n, 11n, 13n, 17n, 19n, 23n, 29n, 31n, 37n];

/** Certain for every number below 3·10²⁴. */
export function isPrime(n) {
  if (n < 2n) return false;
  for (const prime of WITNESSES) if (n % prime === 0n) return n === prime;
  let [odd, twos] = [n - 1n, 0];
  while (!(odd & 1n)) {
    odd >>= 1n;
    twos += 1;
  }
  return WITNESSES.every((witness) => {
    let x = power(witness, odd, n);
    if (x === 1n || x === n - 1n) return true;
    for (let step = 1; step < twos; step += 1) {
      x = (x * x) % n;
      if (x === n - 1n) return true;
    }
    return false;
  });
}

/** Pollard's rho: finds a divisor of a number that is not a prime. */
function divisor(n) {
  if (!(n & 1n)) return 2n;
  for (let c = 1n; ; c += 1n) {
    const next = (x) => (x * x + c) % n;
    let [slow, fast, found] = [2n, 2n, 1n];
    while (found === 1n) {
      slow = next(slow);
      fast = next(next(fast));
      found = gcd(slow - fast, n);
    }
    if (found !== n) return found;
  }
}

/** [[prime, exponent]], the smallest prime first. */
export function factorise(n) {
  const powers = new Map();
  const add = (prime) => powers.set(prime, (powers.get(prime) ?? 0) + 1);
  let rest = n;
  for (let small = 2n; small < 1000n && small * small <= rest; small += small === 2n ? 1n : 2n) {
    while (rest % small === 0n) {
      add(small);
      rest /= small;
    }
  }
  const split = (value) => {
    if (value === 1n) return;
    if (isPrime(value)) add(value);
    else {
      const part = divisor(value);
      split(part);
      split(value / part);
    }
  };
  split(rest);
  return [...powers].sort(([a], [b]) => (a < b ? -1 : 1));
}

export const divisorCount = (factors) => factors.reduce((total, [, exponent]) => total * BigInt(exponent + 1), 1n);
export const divisorSum = (factors) => factors.reduce((total, [prime, exponent]) => (total * (prime ** BigInt(exponent + 1) - 1n)) / (prime - 1n), 1n);
export const totient = (factors) => factors.reduce((total, [prime, exponent]) => total * prime ** BigInt(exponent - 1) * (prime - 1n), 1n);

export function nextPrime(n) {
  let candidate = n + 1n;
  while (!isPrime(candidate)) candidate += 1n;
  return candidate;
}

export function lastPrime(n) {
  let candidate = n - 1n;
  while (candidate > 1n && !isPrime(candidate)) candidate -= 1n;
  return candidate > 1n ? candidate : null;
}

const DIGITS = '0123456789abcdefghijklmnopqrstuvwxyz';

/** Reads a number written in a base from 2 to 36. Null when a digit does not belong there. */
export function readBase(text, base) {
  const digits = text.trim().toLowerCase().replace(/^-/, '');
  if (!digits) return null;
  let value = 0n;
  for (const digit of digits) {
    const place = DIGITS.indexOf(digit);
    if (place < 0 || place >= base) return null;
    value = value * BigInt(base) + BigInt(place);
  }
  return text.trim().startsWith('-') ? -value : value;
}
