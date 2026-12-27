---
title: Làm việc với số thực
topic: Khi viết code
summary: Vì sao 0.1 + 0.2 khác 0.3, cách so sánh, làm tròn, và khi nào nên tránh số thực hoàn toàn.
keywords: double, float, epsilon, lam tron, sai so, sqrt, can bac hai, chia lay tran
---
Máy tính lưu số thực trong hệ nhị phân nên $0{,}1$ không lưu chính xác được. `0.1 + 0.2 == 0.3` cho kết quả sai.

## Ba quy tắc

1. Luôn dùng `double`, không dùng `float`. `double` đúng khoảng 15 chữ số, `float` chỉ khoảng 7.
2. Không so sánh hai số thực bằng `==`. Hãy xem chúng có **gần nhau** không:

```cpp
const double SAI_SO = 1e-9;          // 0.000000001

if (fabs(a - b) < SAI_SO) {          // khoảng cách rất nhỏ: coi như bằng nhau
    cout << "a bang b";
} else if (a < b) {
    cout << "a nho hon b";
} else {
    cout << "a lon hon b";
}
```

3. Làm được bằng số nguyên thì **đừng** dùng số thực.

## Tránh số thực

- So sánh hai phân số $\frac{a}{b}$ và $\frac{c}{d}$ với mẫu dương: so $a \cdot d$ với $c \cdot b$.
- So sánh khoảng cách giữa các điểm: so bình phương, không cần lấy căn.
- Tiền có hai chữ số lẻ: nhân lên $100$ và làm với số nguyên.
- Chia làm tròn lên, với $a \ge 0$ và $b > 0$: `(a + b - 1) / b`. Đừng viết `ceil(a / b)`, vì `a / b` đã là phép chia nguyên rồi.

## Căn bậc hai của số nguyên

`sqrt` trả về số thực, có thể lệch một đơn vị khi số lớn. Lấy kết quả rồi chỉnh lại cho đúng. Chương trình này lấy phần nguyên của căn, rồi kiểm tra $n$ có phải số chính phương không, với $n$ đến $10^{18}$:

```text
Nhập:
1000000000000000000

In ra:
1000000000
YES
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// Phần nguyên của căn bậc hai: số lớn nhất mà bình phương không vượt quá n
long long can_bac_hai(long long n) {
    long long r = sqrt(n);
    while (r * r > n) {                  // lớn quá thì lùi lại
        r--;
    }
    while ((r + 1) * (r + 1) <= n) {     // còn tăng được thì tăng
        r++;
    }
    return r;
}

int main() {
    long long n;
    cin >> n;
    long long r = can_bac_hai(n);
    cout << r << "\n";
    if (r * r == n) {
        cout << "YES";
    } else {
        cout << "NO";
    }
    return 0;
}
```

Trong Python có sẵn `math.isqrt(n)`, luôn đúng.

Tương tự, đừng dùng `pow(a, b)` của C++ cho số nguyên. Nó tính bằng số thực, và `(int)pow(10, 2)` có máy cho ra $99$. Hãy nhân bằng vòng lặp hoặc viết [luỹ thừa nhanh](/wiki/luy-thua-nhanh/).

## Làm tròn và in ra

| Cần | Viết | Với `x = 2.7` | Với `x = -2.7` |
|---|---|---|---|
| Làm tròn đến số nguyên gần nhất | `round(x)` | 3 | -3 |
| Làm tròn xuống | `floor(x)` | 2 | -3 |
| Làm tròn lên | `ceil(x)` | 3 | -2 |
| Bỏ phần lẻ | `(long long)x` | 2 | -2 |

Ba hàm đầu trả về số thực. Cần số nguyên thì đổi kiểu: `long long r = round(x);`

In đúng 2 chữ số sau dấu phẩy: `cout << fixed << setprecision(2) << x;`

Khi kết quả gần bằng $0$, chương trình có thể in ra `-0.00`. Nếu trình chấm so từng ký tự, hãy thêm dòng này trước khi in 2 chữ số:

```cpp
if (fabs(x) < 0.005) {
    x = 0;
}
```

## Số pi và góc

```cpp
const double PI = acos(-1.0);           // 3.14159265...

double do_goc = 30;
double radian = do_goc * PI / 180;      // sin, cos nhận góc theo radian
cout << sin(radian);                    // 0.5
```
