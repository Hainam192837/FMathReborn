---
title: Làm việc với số thực
topic: Khi viết code
summary: Vì sao 0.1 + 0.2 khác 0.3, cách so sánh, làm tròn, và khi nào nên tránh số thực hoàn toàn.
keywords: double, float, epsilon, lam tron, sai so, sqrt, can bac hai, chia lay tran
---
Máy tính lưu số thực trong hệ nhị phân nên $0{,}1$ không lưu chính xác được. `0.1 + 0.2 == 0.3` cho kết quả sai.

## Ba quy tắc

1. Luôn dùng `double`, không dùng `float`. `double` đúng khoảng 15 chữ số, `float` chỉ khoảng 7.
2. Không so sánh bằng `==`. So khoảng cách với một số rất nhỏ:

```cpp
const double EPS = 1e-9;
bool equal = fabs(a - b) < EPS;
bool less_than = a < b - EPS;
```

3. Làm được bằng số nguyên thì **đừng** dùng số thực.

## Tránh số thực

- So sánh hai phân số $\frac{a}{b}$ và $\frac{c}{d}$ với mẫu dương: so $a \cdot d$ với $c \cdot b$.
- So sánh khoảng cách giữa các điểm: so bình phương, không cần lấy căn.
- Tiền có hai chữ số lẻ: nhân lên $100$ và làm với số nguyên.
- Chia làm tròn lên, với $a \ge 0$ và $b > 0$: `(a + b - 1) / b`. Đừng viết `ceil(a / b)`, vì `a / b` đã là phép chia nguyên rồi.

## Căn bậc hai của số nguyên

`sqrt` trả về `double`, có thể lệch một đơn vị khi số lớn. Lấy kết quả rồi chỉnh lại:

```cpp
long long isqrt(long long n) {
    long long r = sqrtl((long double)n);
    while (r * r > n) r--;
    while ((r + 1) * (r + 1) <= n) r++;
    return r;
}

bool is_square(long long n) {
    return n >= 0 && isqrt(n) * isqrt(n) == n;
}
```

Trong Python có sẵn `math.isqrt(n)`, luôn đúng.

Tương tự, đừng dùng `pow(a, b)` của C++ cho số nguyên. Nó tính bằng số thực, và `(int)pow(10, 2)` có máy cho ra $99$. Hãy nhân bằng vòng lặp hoặc viết [luỹ thừa nhanh](/wiki/luy-thua-nhanh/).

## Làm tròn và in ra

| Cần | Viết |
|---|---|
| Làm tròn đến số nguyên gần nhất | `llround(x)` |
| Làm tròn xuống, kể cả số âm | `floor(x)` |
| Làm tròn lên | `ceil(x)` |
| Bỏ phần lẻ | `(long long)x` |
| In đúng 2 chữ số sau dấu phẩy | `cout << fixed << setprecision(2) << x` |

Với số âm, bỏ phần lẻ và làm tròn xuống khác nhau: $-2{,}5$ thành $-2$ và $-3$.

Khi kết quả gần bằng $0$, chương trình có thể in ra `-0.00`. Nếu trình chấm so từng ký tự, hãy thêm `if (fabs(x) < 0.005) x = 0;` trước khi in 2 chữ số.

## Hằng số

```cpp
const double PI = acos(-1.0);
```

Các hàm `sin`, `cos`, `atan2` dùng radian. Đổi độ sang radian: nhân với $\pi / 180$.
