---
title: Hình học toạ độ
topic: Hình học
summary: Khoảng cách, tích chéo, diện tích đa giác, định lý Pick, giao điểm hai đường thẳng, điểm nằm trong tam giác.
keywords: toa do, tich cheo, tich co huong, dien tich da giac, pick, giao diem, duong thang, diem trong tam giac, hai duong tron, geometry, shoelace
problems: fmgoctoado hsg9hn04b fmhutbui hsg12tg21b fmvuoncam
---
Toạ độ nguyên thì cố tính bằng số nguyên đến cùng: so sánh bình phương của khoảng cách, so sánh hai lần diện tích. Chỉ chia và lấy căn ở bước in ra.

## Bảng công thức

Hai điểm $A(x_1, y_1)$ và $B(x_2, y_2)$:

| Cần | Công thức |
|---|---|
| Bình phương khoảng cách | $(x_1 - x_2)^2 + (y_1 - y_2)^2$ |
| Trung điểm | $\left(\dfrac{x_1 + x_2}{2},\ \dfrac{y_1 + y_2}{2}\right)$ |
| Điểm đối xứng với $A$ qua $B$ | $(2x_2 - x_1,\ 2y_2 - y_1)$ |
| Số điểm toạ độ nguyên trên đoạn $AB$, kể cả hai đầu | ƯCLN của $\lvert x_1 - x_2 \rvert$ và $\lvert y_1 - y_2 \rvert$, cộng $1$ |

Một điểm $(x, y)$:

| Phép biến đổi | Điểm mới |
|---|---|
| Đối xứng qua trục hoành, qua trục tung | $(x, -y)$, $(-x, y)$ |
| Đối xứng qua đường $y = x$ | $(y, x)$ |
| Quay 90° quanh gốc toạ độ, ngược chiều kim đồng hồ | $(-y, x)$ |
| Quay 90° quanh gốc toạ độ, cùng chiều kim đồng hồ | $(y, -x)$ |
| Quay góc $t$ quanh gốc toạ độ, ngược chiều kim đồng hồ | $(x \cos t - y \sin t,\ x \sin t + y \cos t)$ |

Quay quanh một điểm khác thì trừ toạ độ điểm đó, quay, rồi cộng lại.

## Tích chéo

Với ba điểm $A, B, C$, tích chéo là

$$(x_B - x_A)(y_C - y_A) - (x_C - x_A)(y_B - y_A)$$

Hầu hết bài toạ độ chỉ cần đúng công thức này:

- Dấu của nó cho biết đi từ $A$ đến $B$ rồi muốn tới $C$ thì rẽ trái (dương), rẽ phải (âm), hay đi thẳng (bằng $0$).
- Giá trị tuyệt đối của nó bằng **hai lần diện tích** tam giác $ABC$.
- Bằng $0$ nghĩa là ba điểm thẳng hàng.
- Chia giá trị tuyệt đối cho độ dài $AB$ thì được khoảng cách từ $C$ đến đường thẳng $AB$.

## Diện tích đa giác và số điểm nguyên

Các đỉnh cho theo thứ tự đi một vòng. Với mỗi cạnh nối $(x_1, y_1)$ tới $(x_2, y_2)$, cộng $x_1 y_2 - x_2 y_1$. Đi hết một vòng, giá trị tuyệt đối của tổng là hai lần diện tích. Đa giác lõm cũng đúng, miễn là các cạnh không cắt nhau.

**Định lý Pick**: đa giác có các đỉnh nguyên, diện tích $S$, có $B$ điểm nguyên trên cạnh và $I$ điểm nguyên nằm hẳn bên trong thì

$$S = I + \frac{B}{2} - 1$$

Chương trình in diện tích, số điểm nguyên trên cạnh và số điểm nguyên bên trong:

```text
Nhập:
4
0 0
4 0
4 3
0 5

In ra:
16.0 14 10
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long x[100005], y[100005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> x[i] >> y[i];
    }
    x[n + 1] = x[1];                         // cạnh cuối nối về đỉnh đầu
    y[n + 1] = y[1];

    long long hai_lan_dien_tich = 0;
    long long tren_canh = 0;
    for (int i = 1; i <= n; i++) {
        hai_lan_dien_tich += x[i] * y[i + 1] - x[i + 1] * y[i];
        tren_canh += __gcd(abs(x[i] - x[i + 1]), abs(y[i] - y[i + 1]));
    }
    hai_lan_dien_tich = abs(hai_lan_dien_tich);

    // Định lý Pick, nhân hai vế với 2
    long long ben_trong = (hai_lan_dien_tich - tren_canh + 2) / 2;
    cout << fixed << setprecision(1) << hai_lan_dien_tich / 2.0;
    cout << " " << tren_canh << " " << ben_trong;
    return 0;
}
```

## Điểm nằm trong tam giác

Đi một vòng quanh tam giác. Điểm nằm bên trong thì luôn ở cùng một phía của cả ba cạnh, nên ba tích chéo cùng dấu. Có tích bằng $0$ và hai tích kia không trái dấu thì điểm nằm trên cạnh.

Nhập ba đỉnh rồi tới điểm cần xét:

```text
Nhập:
0 0
6 0
0 6
2 3

In ra:
ben trong
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct Diem {
    long long x;
    long long y;
};

long long tich_cheo(Diem A, Diem B, Diem C) {
    return (B.x - A.x) * (C.y - A.y) - (C.x - A.x) * (B.y - A.y);
}

int main() {
    Diem A, B, C, M;
    cin >> A.x >> A.y >> B.x >> B.y >> C.x >> C.y >> M.x >> M.y;
    long long t1 = tich_cheo(A, B, M);
    long long t2 = tich_cheo(B, C, M);
    long long t3 = tich_cheo(C, A, M);

    bool co_duong = (t1 > 0 || t2 > 0 || t3 > 0);
    bool co_am = (t1 < 0 || t2 < 0 || t3 < 0);
    if (co_duong && co_am) {
        cout << "ben ngoai";                 // có cạnh nằm khác phía
    } else if (t1 == 0 || t2 == 0 || t3 == 0) {
        cout << "tren canh";
    } else {
        cout << "ben trong";
    }
    return 0;
}
```

Làm y như vậy với mọi cạnh thì xét được điểm trong đa giác **lồi** bất kỳ.

## Giao điểm hai đường thẳng

Đường thẳng qua $(x_1, y_1)$ và $(x_2, y_2)$ viết được thành $ax + by = c$ với

$$a = y_2 - y_1,\ \ b = x_1 - x_2,\ \ c = a x_1 + b y_1$$

Có hai đường $a_1 x + b_1 y = c_1$ và $a_2 x + b_2 y = c_2$ thì đặt $D = a_1 b_2 - a_2 b_1$. Khi $D \ne 0$, giao điểm là

$$x = \frac{c_1 b_2 - c_2 b_1}{D}, \quad y = \frac{a_1 c_2 - a_2 c_1}{D}$$

Khi $D = 0$, hai đường song song hoặc trùng nhau.

Nhập hai điểm của đường thứ nhất, rồi hai điểm của đường thứ hai:

```text
Nhập:
0 0 4 4
0 2 2 0

In ra:
1.000 1.000
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long x1, y1, x2, y2;            // hai điểm của đường thứ nhất
    long long x3, y3, x4, y4;            // hai điểm của đường thứ hai
    cin >> x1 >> y1 >> x2 >> y2;
    cin >> x3 >> y3 >> x4 >> y4;

    // Bước 1: viết mỗi đường thành a*x + b*y = c
    long long a1 = y2 - y1, b1 = x1 - x2, c1 = a1 * x1 + b1 * y1;
    long long a2 = y4 - y3, b2 = x3 - x4, c2 = a2 * x3 + b2 * y3;

    // Bước 2: giải hệ hai phương trình
    long long D = a1 * b2 - a2 * b1;
    long long tu_x = c1 * b2 - c2 * b1;
    long long tu_y = a1 * c2 - a2 * c1;
    if (D < 0) {                         // cho mẫu số dương, để không in ra -0.000
        D = -D;
        tu_x = -tu_x;
        tu_y = -tu_y;
    }
    if (D != 0) {
        cout << fixed << setprecision(3);
        cout << (double)tu_x / D << " " << (double)tu_y / D;
    } else if (tu_x == 0 && tu_y == 0) {
        cout << "trung nhau";
    } else {
        cout << "song song";
    }
    return 0;
}
```

Hệ hai phương trình bậc nhất hai ẩn cũng giải bằng đúng đoạn này.

## Vị trí của hai đường tròn

Gọi $d$ là khoảng cách hai tâm, hai bán kính là $R \ge r$, hai tâm khác nhau.

| Vị trí | Điều kiện | Số điểm chung |
|---|---|---|
| Ngoài nhau | $d > R + r$ | 0 |
| Tiếp xúc ngoài | $d = R + r$ | 1 |
| Cắt nhau | $R - r < d < R + r$ | 2 |
| Tiếp xúc trong | $d = R - r$ | 1 |
| Hình bé nằm hẳn trong hình lớn | $d < R - r$ | 0 |

Để khỏi dùng căn, so $d^2$ với $(R + r)^2$ và $(R - r)^2$.
