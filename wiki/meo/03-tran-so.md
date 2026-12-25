---
title: Tràn số
topic: Khi viết code
summary: Khi nào int không đủ, vì sao long long ans = a * b vẫn sai, và cách nhân hai số 10^18.
keywords: overflow, long long, int, int128, gioi han kieu du lieu
problems: fmtongdoan
---
| Kiểu | Lớn nhất | Nhớ nhanh |
|---|---|---|
| `int` | $2147483647$ | khoảng $2 \cdot 10^9$ |
| `unsigned int` | $4294967295$ | khoảng $4 \cdot 10^9$ |
| `long long` | $9223372036854775807$ | khoảng $9 \cdot 10^{18}$ |
| `unsigned long long` | $18446744073709551615$ | khoảng $1{,}8 \cdot 10^{19}$ |
| `__int128` | khoảng $1{,}7 \cdot 10^{38}$ | không in được bằng `cout` |

Tràn số không báo lỗi. Chương trình vẫn chạy và in ra một số vô nghĩa, thường là số âm.

## Bẫy hay gặp nhất

```cpp
int a = 100000, b = 100000;
long long wrong = a * b;       // sai: nhân xong bằng int rồi mới gán
long long right = 1LL * a * b; // đúng
```

Kiểu của phép tính do **các số hạng** quyết định, không phải do biến nhận kết quả. Nhân thêm `1LL` ở đầu là cách sửa ngắn nhất.

Những chỗ khác cũng dính lỗi này:

- `accumulate(a.begin(), a.end(), 0)` cộng bằng `int`. Viết `0LL`.
- `1 << 40` sai. Viết `1LL << 40`.
- `n * (n - 1) / 2` tràn từ $n = 46342$ khi `n` là `int`.
- `abs(x)` với `x` là `INT_MIN` không có kết quả đúng.
- `v.size() - 1` khi `v` rỗng ra một số khổng lồ, vì `size()` không có số âm. Viết `(int)v.size() - 1`.

## Cách kiểm tra trước khi nhân

Muốn biết `a * b > limit` mà không tính tích, với các số dương:

```cpp
bool too_big = a > limit / b;
```

## Nhân hai số cỡ $10^{18}$ rồi lấy dư

```cpp
long long mul_mod(long long a, long long b, long long m) {
    return (__int128)a * b % m;
}
```

`__int128` chỉ có ở g++ bản 64-bit. Máy chấm FMath dùng được, nhưng bản g++ 32-bit trong một số bộ cài trên Windows sẽ báo lỗi, nên đi thi thì thử trước trên máy thi.

In một số `__int128` không âm thì tự tách chữ số:

```cpp
void print(__int128 x) {
    if (x > 9) print(x / 10);
    cout << char('0' + (int)(x % 10));
}
```

## Có nên dùng long long ở mọi nơi?

Trong bài thi thì nên, trừ khi mảng quá lớn so với giới hạn bộ nhớ. `long long` tốn gấp đôi bộ nhớ nhưng tốc độ tính gần như không đổi. Đừng viết `#define int long long`: nó làm khó đọc và khiến bạn quên mất vì sao cần nó.

Python không bao giờ tràn số nguyên, nhưng số càng dài tính càng chậm. Khi đề yêu cầu lấy dư, hãy lấy dư ở mỗi bước chứ đừng đợi đến cuối.
