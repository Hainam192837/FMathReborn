---
title: ƯCLN, BCNN và Euclid mở rộng
topic: Số học
summary: Thuật toán Euclid, cách tránh tràn khi tính bội chung, và giải phương trình ax + by = c.
keywords: gcd, lcm, ucln, bcnn, euclid mo rong, phuong trinh nghiem nguyen
---
## Ước chung lớn nhất

Thuật toán Euclid chỉ có một ý: ƯCLN của $a$ và $b$ bằng ƯCLN của $b$ và số dư khi chia $a$ cho $b$. Cứ thay như vậy tới khi số dư bằng $0$.

Ví dụ với $48$ và $18$:

| `a` | `b` | Số dư của `a` chia `b` |
|---|---|---|
| 48 | 18 | 12 |
| 18 | 12 | 6 |
| 12 | 6 | 0 |
| **6** | 0 | dừng, ƯCLN là 6 |

## Bội chung nhỏ nhất

Gọi $g$ là ƯCLN của $a$ và $b$. Khi đó BCNN của chúng là

$$\frac{a}{g} \cdot b$$

Chia trước rồi mới nhân. Viết `a * b / ucln(a, b)` có thể tràn dù kết quả cuối vẫn vừa kiểu dữ liệu.

```text
Nhập:
48 18

In ra:
6 144
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// Ước chung lớn nhất
long long ucln(long long a, long long b) {
    while (b != 0) {
        long long du = a % b;
        a = b;
        b = du;
    }
    return a;
}

// Bội chung nhỏ nhất
long long bcnn(long long a, long long b) {
    return a / ucln(a, b) * b;      // chia trước, nhân sau
}

int main() {
    long long a, b;
    cin >> a >> b;
    cout << ucln(a, b) << " " << bcnn(a, b);
    return 0;
}
```

Cứ hai bước thì số giảm ít nhất một nửa, nên hàm `ucln` chỉ mất $O(\log a)$.

C++ có sẵn hàm `__gcd(a, b)`, dùng được ở mọi phiên bản. Hai tham số phải cùng kiểu: khi `x` là `long long` thì viết `__gcd(x, 10LL)`.

## Ước chung của cả dãy

Tính dồn từng số một. Bắt đầu từ $0$ được, vì ƯCLN của $0$ và $x$ là $x$.

```cpp
long long g = 0;
for (int i = 1; i <= n; i++) {
    g = ucln(g, a[i]);        // g là ước chung lớn nhất của i số đầu tiên
}
```

BCNN của cả dãy cũng làm như vậy (bắt đầu từ $1$), nhưng nó tăng rất nhanh: chỉ $40$ số đầu tiên đã có BCNN khoảng $5 \cdot 10^{15}$.

## Rút gọn phân số

Chia cả tử và mẫu cho ƯCLN của chúng. Có số âm thì nhớ lấy giá trị tuyệt đối trước khi tính ƯCLN, và đưa dấu lên tử.

## Euclid mở rộng: giải ax + by = c

Cho ba số nguyên dương $a, b, c$. Tìm hai số nguyên $x, y$ (có thể âm) sao cho $ax + by = c$.

Gọi $g$ là ƯCLN của $a$ và $b$. Phương trình có nghiệm khi và chỉ khi $c$ chia hết cho $g$. Vì vậy giải $ax + by = g$ trước, rồi nhân cả $x$ và $y$ với $c / g$.

```text
Nhập:
48 18 30

In ra:
-5 15
```

Thử lại: $48 \cdot (-5) + 18 \cdot 15 = -240 + 270 = 30$.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long x, y;      // nghiệm của a * x + b * y = ucln(a, b)

// Trả về ucln(a, b), đồng thời đặt nghiệm vào x và y
long long euclid_mo_rong(long long a, long long b) {
    if (b == 0) {            // a * 1 + 0 * 0 = a
        x = 1;
        y = 0;
        return a;
    }

    long long g = euclid_mo_rong(b, a % b);

    // Bây giờ x và y thoả mãn:  b * x + (a % b) * y = g
    // Mà a % b = a - (a / b) * b, thay vào rồi gom lại theo a và b:
    //     a * y + b * (x - (a / b) * y) = g
    long long x_moi = y;
    long long y_moi = x - (a / b) * y;
    x = x_moi;
    y = y_moi;
    return g;
}

int main() {
    long long a, b, c;
    cin >> a >> b >> c;
    long long g = euclid_mo_rong(a, b);
    if (c % g != 0) {
        cout << "vo nghiem";
    } else {
        cout << x * (c / g) << " " << y * (c / g);
    }
    return 0;
}
```

Có một nghiệm $(x, y)$ thì có vô số nghiệm. Chúng có dạng dưới đây, với $k$ nguyên bất kỳ:

$$x + k \cdot \frac{b}{g}, \qquad y - k \cdot \frac{a}{g}$$

## Khi nào nghĩ tới ƯCLN

- Cắt hình chữ nhật thành các hình vuông bằng nhau, lớn nhất có thể.
- Các bước nhảy độ dài $a$ và $b$ (tới lui tuỳ ý): đến được đúng những vị trí chia hết cho ƯCLN của $a$ và $b$.
- Số điểm nguyên trên đoạn thẳng nối $(0, 0)$ với $(a, b)$ là ƯCLN của $a, b$ cộng $1$, khi $a, b$ không âm và không cùng bằng $0$.
