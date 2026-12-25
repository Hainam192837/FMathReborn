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
| `floor`, `ceil`, `round` | Làm tròn xuống, lên, gần nhất | Trả về `double` |
| `__gcd(a, b)` | Ước chung lớn nhất | Hai tham số cùng kiểu |
| `max({a, b, c})` | Lớn nhất của nhiều số | Nhớ dấu ngoặc nhọn |

## Chia và lấy dư với số âm

C++ làm tròn phép chia về phía $0$: `-7 / 2` là `-3` và `-7 % 2` là `-1`. Python làm tròn xuống: `-7 // 2` là `-4` và `-7 % 2` là `1`.

```cpp
long long floor_div(long long a, long long b) {   // b > 0
    return a >= 0 ? a / b : -((-a + b - 1) / b);
}

long long mod(long long a, long long b) {         // luôn từ 0 đến b - 1
    return (a % b + b) % b;
}
```

## Tổng đáng thuộc

$$1 + 2 + \dots + n = \frac{n(n+1)}{2}$$

$$1^2 + 2^2 + \dots + n^2 = \frac{n(n+1)(2n+1)}{6}$$

$$1^3 + 2^3 + \dots + n^3 = \left(\frac{n(n+1)}{2}\right)^2$$

$$1 + q + q^2 + \dots + q^n = \frac{q^{n+1} - 1}{q - 1} \quad (q \ne 1)$$

Tổng các số lẻ $1 + 3 + \dots + (2n - 1)$ bằng $n^2$. Cấp số cộng thì lấy (số đầu + số cuối) nhân số số hạng rồi chia $2$.

## Đếm trong khoảng

- Có bao nhiêu số từ $a$ đến $b$ chia hết cho $k$, với $1 \le a \le b$: `b / k - (a - 1) / k`.
- Số chữ số của $n > 0$: đếm bằng vòng lặp chia $10$, hoặc `to_string(n).size()`. Tránh `log10`, nó sai ở gần luỹ thừa của $10$.
- Số chữ số $0$ ở cuối của $n!$: $\lfloor n/5 \rfloor + \lfloor n/25 \rfloor + \lfloor n/125 \rfloor + \dots$

## Hình học cơ bản

Khoảng cách trên bảng khi đi bốn hướng: $|x_1 - x_2| + |y_1 - y_2|$. Đi tám hướng: $\max(|x_1 - x_2|, |y_1 - y_2|)$.

Hai lần diện tích tam giác có ba đỉnh toạ độ nguyên, không cần số thực:

```cpp
long long cross(long long ax, long long ay, long long bx, long long by, long long cx, long long cy) {
    return (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
}
```

Dấu của nó cho biết hướng: dương là rẽ trái (đi từ A qua B tới C), âm là rẽ phải, $0$ là thẳng hàng. Lấy giá trị tuyệt đối rồi chia $2$ là diện tích.

Ba cạnh $a \le b \le c$ tạo thành tam giác khi $a + b > c$. Tam giác vuông khi $a^2 + b^2 = c^2$. Diện tích theo ba cạnh (Heron): $\sqrt{p(p-a)(p-b)(p-c)}$ với $p = \frac{a+b+c}{2}$.
