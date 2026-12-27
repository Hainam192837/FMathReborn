---
title: Thao tác bit
topic: Khi viết code
summary: Các phép bit hay dùng, mẹo với xor, và cách duyệt tập con của một tập con.
keywords: bit, bitwise, xor, and, or, dich bit, popcount, bitmask, luy thua cua 2
---
Bit là các chữ số $0$ và $1$ khi viết một số ở hệ nhị phân. Ví dụ $12$ viết là `1100`. Bit đánh số từ $0$, từ **phải** sang trái: số $12$ có bit 2 và bit 3 bằng $1$.

## Bảng phép tính

Cột cuối là kết quả với `x = 12`, tức `1100`.

| Việc | Viết | Ví dụ |
|---|---|---|
| Xem bit thứ `i` là 0 hay 1 | `(x >> i) & 1` | `i = 2` thì được 1 |
| Bật bit thứ `i` lên 1 | <code>x &#124; (1LL &lt;&lt; i)</code> | `i = 0` thì được 13, tức `1101` |
| Tắt bit thứ `i` về 0 | `x & ~(1LL << i)` | `i = 2` thì được 8, tức `1000` |
| Đảo bit thứ `i` | `x ^ (1LL << i)` | `i = 3` thì được 4, tức `0100` |
| Giữ lại bit 1 thấp nhất | `x & -x` | 4, tức `0100` |
| Xoá bit 1 thấp nhất | `x & (x - 1)` | 8, tức `1000` |
| Có phải luỹ thừa của 2 không | `x > 0 && (x & (x - 1)) == 0` | `false` |
| Số chẵn hay lẻ | `x & 1` | 0, là số chẵn |
| Số gồm `n` bit 1 | `(1LL << n) - 1` | `n = 4` thì được 15, tức `1111` |

`x >> i` là bỏ đi `i` bit bên phải, tức chia cho $2^i$. `1LL << i` là $2^i$.

## Hàm có sẵn của g++

| Hàm | Kết quả | Với `x = 12` |
|---|---|---|
| `__builtin_popcountll(x)` | Có bao nhiêu bit 1 | 2 |
| `__builtin_ctzll(x)` | Vị trí bit 1 thấp nhất | 2 |
| `63 - __builtin_clzll(x)` | Vị trí bit 1 cao nhất, tức phần nguyên của $\log_2 x$ | 3 |

Hai hàm cuối không được gọi với $x = 0$. Bản không có `ll` ở cuối chỉ nhìn 32 bit, dùng với `long long` là sai.

## Cẩn thận thứ tự ưu tiên

Máy không hiểu theo ý bạn nếu thiếu ngoặc:

| Viết | Máy hiểu là | Phải viết |
|---|---|---|
| `x & 1 == 0` | `x & (1 == 0)` | `(x & 1) == 0` |
| `1 << n - 1` | `1 << (n - 1)` | `(1 << n) - 1` |

## Mẹo với xor

Xor (viết là `^`) so từng bit: khác nhau thì được $1$, giống nhau thì được $0$. Vì vậy `a ^ a` bằng $0$, và `a ^ 0` bằng `a`.

Ví dụ: mọi số trong dãy đều xuất hiện hai lần, chỉ có một số xuất hiện một lần. Tìm số đó.

```text
Nhập:
5
7 3 9 3 7

In ra:
9
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    long long con_lai = 0;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        con_lai = con_lai ^ x;       // hai số giống nhau tự xoá nhau thành 0
    }
    cout << con_lai;
    return 0;
}
```

Vài tính chất nữa:

- Xor của một đoạn cũng tính bằng [mảng cộng dồn](/wiki/mang-cong-don/): thay phép cộng và phép trừ bằng `^`.
- Xor của các số từ $1$ đến $n$ chỉ phụ thuộc vào số dư khi chia $n$ cho $4$: dư $0, 1, 2, 3$ thì kết quả lần lượt là $n$, $1$, $n + 1$, $0$.
- `a + b` bằng `(a ^ b) + 2 * (a & b)`.

## Xét từng bit riêng

Tính tổng của `a[i] ^ a[j]` trên mọi cặp. Hai vòng lặp thì quá chậm. Thay vào đó, xét riêng từng bit: hai số khác nhau ở bit nào thì góp thêm luỹ thừa của $2$ tương ứng với bit đó. Vậy chỉ cần đếm số cặp khác nhau ở từng bit.

```text
Nhập:
3
1 2 7

In ra:
14
```

Ba cặp cho $3$, $6$ và $5$, cộng lại là $14$.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1000005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    long long tong = 0;
    for (int bit = 0; bit < 30; bit++) {          // các số nhỏ hơn 2^30
        long long so_bit_1 = 0;                   // có mấy số mà bit này bằng 1
        for (int i = 1; i <= n; i++) {
            if ((a[i] >> bit) & 1) {
                so_bit_1++;
            }
        }
        long long so_bit_0 = n - so_bit_1;
        long long so_cap = so_bit_1 * so_bit_0;   // một số có, một số không
        tong += so_cap * (1LL << bit);            // mỗi cặp góp thêm 2^bit
    }
    cout << tong;
    return 0;
}
```

Từ $n^2$ bước chỉ còn $30n$ bước.

## Duyệt tập con

Dùng một số để ghi lại đã chọn những phần tử nào: bit thứ $i$ bằng $1$ là có chọn phần tử $i$. Cách duyệt **mọi** tập con có ở trang [đệ quy và quay lui](/wiki/de-quy-quay-lui/).

Đôi khi chỉ cần duyệt các tập con **của một tập cho trước**. Ví dụ tập `13`, tức `1101`, có các tập con khác rỗng là:

```text
Nhập:
13

In ra:
13 12 9 8 5 4 1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int tap;
    cin >> tap;
    int con = tap;                    // bắt đầu từ chính nó
    while (con > 0) {
        cout << con << " ";
        con = (con - 1) & tap;        // tập con kế tiếp, nhỏ hơn
    }
    return 0;
}
```

Trừ $1$ rồi giữ lại những bit có trong `tap` thì được đúng tập con lớn nhất nhỏ hơn `con`. Làm việc này cho mọi tập của $n$ phần tử mất tổng cộng $3^n$ bước, không phải $4^n$. Với $n = 15$ là khoảng 14 triệu.
