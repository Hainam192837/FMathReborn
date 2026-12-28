---
title: Hàm toán học trong C++
topic: C++
summary: Các hàm làm tròn, căn, logarit, và những công thức số học đáng thuộc.
keywords: cmath, abs, sqrt, pow, log, floor, ceil, round, hypot, atan2, cong thuc, dien tich, tong day so
---
## Hàm có sẵn

| Hàm | Việc | Chú ý |
|---|---|---|
| `abs(x)` | Giá trị tuyệt đối | Có `<cmath>` và `<cstdlib>` thì đúng với mọi kiểu |
| `sqrt(x)` | Căn bậc hai | Số nguyên lớn có thể lệch 1, xem [số thực](/wiki/so-thuc/) |
| `cbrt(x)` | Căn bậc ba | |
| `hypot(x, y)` | $\sqrt{x^2 + y^2}$ | |
| `pow(x, y)` | $x^y$ | Kết quả là số thực, đừng dùng cho số nguyên |
| `log(x)`, `log2(x)`, `log10(x)` | Logarit cơ số $e$, $2$, $10$ | |
| `floor`, `ceil`, `round` | Làm tròn xuống, lên, gần nhất | Trả về số thực |
| `__gcd(a, b)` | Ước chung lớn nhất | Hai số phải cùng kiểu |
| `max({a, b, c})` | Lớn nhất của nhiều số | Nhớ dấu ngoặc nhọn |

## Chia và lấy dư với số âm

C++ bỏ phần lẻ khi chia: `-7 / 2` là `-3` và `-7 % 2` là `-1`. Python thì làm tròn xuống: `-7 // 2` là `-4` và `-7 % 2` là `1`.

Muốn C++ cho kết quả giống Python (số dư luôn từ $0$ đến $b - 1$) thì viết hai hàm:

```text
Nhập:
-7 2

In ra:
-4 1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// Số dư luôn từ 0 đến b - 1, cần b > 0
long long lay_du(long long a, long long b) {
    long long du = a % b;
    if (du < 0) {
        du += b;                     // -1 thành 1 khi b = 2
    }
    return du;
}

// Thương làm tròn xuống, cần b > 0
long long chia_xuong(long long a, long long b) {
    return (a - lay_du(a, b)) / b;   // bỏ phần dư đi thì chia hết
}

int main() {
    long long a, b;
    cin >> a >> b;
    cout << chia_xuong(a, b) << " " << lay_du(a, b);
    return 0;
}
```

## Tổng đáng thuộc

$$1 + 2 + \dots + n = \frac{n(n+1)}{2}$$

$$1^2 + 2^2 + \dots + n^2 = \frac{n(n+1)(2n+1)}{6}$$

$$1^3 + 2^3 + \dots + n^3 = \left(\frac{n(n+1)}{2}\right)^2$$

$$1 + q + q^2 + \dots + q^n = \frac{q^{n+1} - 1}{q - 1} \quad (q \ne 1)$$

Tổng các số lẻ $1 + 3 + \dots + (2n - 1)$ bằng $n^2$. Cấp số cộng thì lấy (số đầu + số cuối) nhân số số hạng rồi chia $2$.

Còn nhiều tổng khác, và cách tính khi đề bắt lấy dư, ở trang [công thức tính tổng](/wiki/cong-thuc-tinh-tong/).

## Đếm trong khoảng

- Có bao nhiêu số từ $a$ đến $b$ chia hết cho $k$, với $1 \le a \le b$: `b / k - (a - 1) / k`.
- Số chữ số của $n > 0$: đếm bằng vòng lặp chia $10$, hoặc `to_string(n).size()`. Tránh `log10`, nó sai ở gần luỹ thừa của $10$.
- Số chữ số $0$ ở cuối của $n!$: $\lfloor n/5 \rfloor + \lfloor n/25 \rfloor + \lfloor n/125 \rfloor + \dots$

Công thức cuối viết thành code rất gọn, cứ chia cho $5$ rồi cộng lại:

```text
Nhập:
100

In ra:
24
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    long long so_chu_so_0 = 0;
    while (n > 0) {
        n = n / 5;               // lần lượt là n/5, n/25, n/125, ...
        so_chu_so_0 += n;
    }
    cout << so_chu_so_0;
    return 0;
}
```

## Hình học cơ bản

Khoảng cách trên bảng khi đi bốn hướng: $|x_1 - x_2| + |y_1 - y_2|$. Đi tám hướng: $\max(|x_1 - x_2|, |y_1 - y_2|)$.

Tính diện tích tam giác có ba đỉnh toạ độ nguyên mà không cần số thực, nhờ **tích chéo**. Tích này bằng hai lần diện tích, và dấu của nó cho biết hướng rẽ khi đi từ A qua B tới C.

```text
Nhập:
0 0
4 0
0 3

In ra:
2 lan dien tich: 12
re trai
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct Diem {
    long long x;
    long long y;
};

long long tich_cheo(Diem A, Diem B, Diem C) {
    // Vectơ từ A đến B, và vectơ từ A đến C
    long long x1 = B.x - A.x, y1 = B.y - A.y;
    long long x2 = C.x - A.x, y2 = C.y - A.y;
    return x1 * y2 - x2 * y1;
}

int main() {
    Diem A, B, C;
    cin >> A.x >> A.y >> B.x >> B.y >> C.x >> C.y;
    long long t = tich_cheo(A, B, C);
    cout << "2 lan dien tich: " << abs(t) << "\n";
    if (t > 0) {
        cout << "re trai";
    } else if (t < 0) {
        cout << "re phai";
    } else {
        cout << "thang hang";
    }
    return 0;
}
```

Ba cạnh $a \le b \le c$ tạo thành tam giác khi $a + b > c$. Tam giác vuông khi $a^2 + b^2 = c^2$. Diện tích theo ba cạnh (Heron): $\sqrt{p(p-a)(p-b)(p-c)}$ với $p = \frac{a+b+c}{2}$.

Xem thêm [chu vi, diện tích, thể tích](/wiki/chu-vi-dien-tich-the-tich/) và [hình học toạ độ](/wiki/hinh-hoc-toa-do/).
