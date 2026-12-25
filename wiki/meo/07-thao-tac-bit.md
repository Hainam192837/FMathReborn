---
title: Thao tác bit
topic: Khi viết code
summary: Các phép bit hay dùng, mẹo với xor, và cách duyệt tập con của một tập con.
keywords: bit, bitwise, xor, and, or, dich bit, popcount, bitmask, luy thua cua 2
---
## Bảng phép tính

Bit đánh số từ $0$, từ phải sang trái.

| Việc | Viết |
|---|---|
| Bit thứ $i$ có bằng 1 không | `x >> i & 1` |
| Bật bit thứ $i$ | <code>x &#124; (1LL &lt;&lt; i)</code> |
| Tắt bit thứ $i$ | `x & ~(1LL << i)` |
| Đảo bit thứ $i$ | `x ^ (1LL << i)` |
| Lấy bit 1 thấp nhất | `x & -x` |
| Xoá bit 1 thấp nhất | `x & (x - 1)` |
| Có phải luỹ thừa của 2 không | `x > 0 && (x & (x - 1)) == 0` |
| Số chẵn hay lẻ | `x & 1` |
| Số có $n$ bit 1 | `(1LL << n) - 1` |

## Hàm có sẵn của g++

| Hàm | Kết quả |
|---|---|
| `__builtin_popcountll(x)` | Số bit 1 |
| `__builtin_ctzll(x)` | Vị trí bit 1 thấp nhất |
| `63 - __builtin_clzll(x)` | Vị trí bit 1 cao nhất, tức phần nguyên của $\log_2 x$ |

Hai hàm cuối không được gọi với $x = 0$. Bản không có `ll` ở cuối chỉ nhìn 32 bit, dùng với `long long` là sai.

## Cẩn thận thứ tự ưu tiên

`x & 1 == 0` được hiểu là `x & (1 == 0)`. Luôn đặt ngoặc: `(x & 1) == 0`. `1 << n - 1` là `1 << (n - 1)`, không phải `(1 << n) - 1`.

## Mẹo với xor

- $a \oplus a = 0$ và $a \oplus 0 = a$. Mọi số xuất hiện hai lần, trừ một số xuất hiện một lần: xor cả dãy là ra số đó.
- Xor cộng dồn: xor của đoạn $[l, r]$ là $p_r \oplus p_{l-1}$, giống hệt [mảng cộng dồn](/wiki/mang-cong-don/).
- $1 \oplus 2 \oplus \dots \oplus n$ chỉ phụ thuộc vào $n \bmod 4$: lần lượt là $n$, $1$, $n + 1$, $0$ khi số dư là $0, 1, 2, 3$.
- $a + b = (a \oplus b) + 2 \cdot (a \mathbin{\&} b)$.

## Xét từng bit riêng

Tổng của $a_i \oplus a_j$ trên mọi cặp: với mỗi bit, chỉ những cặp khác nhau ở bit đó mới đóng góp. Có $c$ số có bit này bằng 1 thì có $c \cdot (n - c)$ cặp như vậy.

```cpp
long long total = 0;
for (int bit = 0; bit < 30; bit++) {
    long long c = 0;
    for (int x : a) c += x >> bit & 1;
    total += c * (n - c) << bit;
}
```

Hai vòng lặp lồng nhau $O(n^2)$ trở thành $O(30n)$.

## Duyệt tập con

Mọi tập con của $n$ phần tử:

```cpp
for (int mask = 0; mask < (1 << n); mask++) { /* ... */ }
```

Mọi tập con khác rỗng **của một tập** `mask` cho trước:

```cpp
for (int sub = mask; sub > 0; sub = (sub - 1) & mask) { /* ... */ }
```

Làm việc này cho mọi `mask` mất tổng cộng $3^n$ bước, không phải $4^n$. Với $n = 15$ là khoảng 14 triệu.
