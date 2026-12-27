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

long long sai = a * b;                // nhân hai số int: tràn trước khi được gán
long long dung = (long long)a * b;    // đổi a sang long long rồi mới nhân
```

Phép nhân được tính theo kiểu của **hai số đem nhân**, không theo kiểu của biến nhận kết quả. Hai số `int` nhân nhau thì ra `int`, tràn rồi thì gán vào đâu cũng đã muộn. Cách sửa ngắn hơn là nhân thêm `1LL` ở đầu: `1LL * a * b`.

Những chỗ khác cũng dính lỗi này:

- `accumulate(a.begin(), a.end(), 0)` cộng bằng `int`. Viết `0LL`.
- `1 << 40` sai. Viết `1LL << 40`.
- `n * (n - 1) / 2` tràn từ $n = 46342$ khi `n` là `int`.
- `abs(x)` với `x` là số `int` nhỏ nhất không có kết quả đúng.
- `v.size() - 1` khi `v` rỗng ra một số khổng lồ, vì `size()` không có số âm. Viết `(int)v.size() - 1`.

## Cách kiểm tra trước khi nhân

Muốn biết `a * b` có vượt quá `gioi_han` không mà không được nhân (vì sợ tràn) thì chuyển sang phép chia. Với các số nguyên dương:

```cpp
if (a > gioi_han / b) {
    cout << "a * b lon hon gioi han";
}
```

## Nhân hai số cỡ 10^18 rồi lấy dư

Tích của chúng cần tới 36 chữ số, `long long` không chứa nổi. Kiểu `__int128` thì chứa được:

```text
Nhập:
999999999999999999 999999999999999998 1000000007

In ra:
2256
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long a, b, mod;
    cin >> a >> b >> mod;
    __int128 tich = (__int128)a * b;     // đủ chỗ cho tích
    long long ket_qua = tich % mod;      // số dư lại vừa long long
    cout << ket_qua;
    return 0;
}
```

`__int128` chỉ có ở g++ bản 64-bit. Máy chấm FMath dùng được, nhưng bản g++ 32-bit trong một số bộ cài trên Windows sẽ báo lỗi, nên đi thi thì thử trước trên máy thi.

`cout` không in được `__int128`. Phải tự tách từng chữ số:

```cpp
// Đổi một số __int128 không âm thành xâu để in
string thanh_xau(__int128 x) {
    if (x == 0) {
        return "0";
    }
    string s = "";
    while (x > 0) {
        int chu_so = x % 10;             // lấy chữ số cuối
        s += char(chu_so + '0');
        x = x / 10;
    }
    reverse(s.begin(), s.end());         // vừa lấy từ cuối lên nên phải đảo lại
    return s;
}
```

## Có nên dùng long long ở mọi nơi?

Trong bài thi thì nên, trừ khi mảng quá lớn so với giới hạn bộ nhớ. `long long` tốn gấp đôi bộ nhớ nhưng tốc độ tính gần như không đổi. Đừng viết `#define int long long`: nó làm khó đọc và khiến bạn quên mất vì sao cần nó.

Python không bao giờ tràn số nguyên, nhưng số càng dài tính càng chậm. Khi đề yêu cầu lấy dư, hãy lấy dư ở mỗi bước chứ đừng đợi đến cuối.
