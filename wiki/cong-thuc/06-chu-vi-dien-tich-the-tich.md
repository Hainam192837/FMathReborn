---
title: Chu vi, diện tích, thể tích
topic: Hình học
summary: Công thức của các hình quen thuộc, tam giác biết ba cạnh, phần chung của hai hình chữ nhật, cắt và lát hình.
keywords: hinh hoc, tam giac, heron, hinh tron, hinh thang, hinh cau, hinh non, hinh tru, giao hai hinh chu nhat, lat gach, area, volume
problems: hsg9hn24a hsg12hd23a hsg9kt21a hsg9th22a hsg9hd23a hsg9qn19b hsg9tg22d hsg9bdi22b
---
Trong trang này $\pi$ viết trong C++ là `acos(-1.0)`, căn bậc hai là `sqrt`.

## Hình phẳng

| Hình | Chu vi | Diện tích |
|---|---|---|
| Vuông cạnh $a$ | $4a$ | $a^2$ |
| Chữ nhật $a \times b$ | $2(a + b)$ | $ab$ |
| Tam giác, đáy $a$ và chiều cao $h$ | tổng ba cạnh | $\dfrac{ah}{2}$ |
| Tam giác đều cạnh $a$ | $3a$ | $\dfrac{a^2 \sqrt 3}{4}$ |
| Bình hành, đáy $a$ và chiều cao $h$ | hai lần tổng hai cạnh kề | $ah$ |
| Thang, hai đáy $a$, $b$ và chiều cao $h$ | tổng bốn cạnh | $\dfrac{(a+b)h}{2}$ |
| Thoi, hai đường chéo $d$, $e$ | $2\sqrt{d^2 + e^2}$ | $\dfrac{de}{2}$ |
| Tròn bán kính $r$ | $2\pi r$ | $\pi r^2$ |
| Quạt tròn bán kính $r$, góc $x$ độ | cung dài $2\pi r \cdot \dfrac{x}{360}$ | $\pi r^2 \cdot \dfrac{x}{360}$ |

Đường chéo của hình chữ nhật dài $\sqrt{a^2 + b^2}$, của hình vuông dài $a\sqrt 2$. Đường tròn đi qua bốn đỉnh có đường kính bằng đường chéo đó.

Chu vi cố định thì hình chữ nhật càng gần hình vuông, diện tích càng lớn. Diện tích cố định thì càng gần hình vuông, chu vi càng nhỏ.

## Hình khối

| Hình | Diện tích toàn phần | Thể tích |
|---|---|---|
| Lập phương cạnh $a$ | $6a^2$ | $a^3$ |
| Hộp chữ nhật $a \times b \times c$ | $2(ab + bc + ca)$ | $abc$ |
| Trụ bán kính $r$, cao $h$ | $2\pi r^2 + 2\pi r h$ | $\pi r^2 h$ |
| Nón bán kính $r$, cao $h$, đường sinh $l = \sqrt{r^2 + h^2}$ | $\pi r^2 + \pi r l$ | $\dfrac{\pi r^2 h}{3}$ |
| Cầu bán kính $r$ | $4\pi r^2$ | $\dfrac{4\pi r^3}{3}$ |
| Chóp, đáy có diện tích $S$, cao $h$ | đáy cộng các mặt bên | $\dfrac{Sh}{3}$ |

Coi chừng `4 / 3` trong C++ bằng $1$ vì là phép chia số nguyên. Viết `4.0 / 3`, hoặc nhân hết rồi mới chia: `4 * pi * r * r * r / 3`.

## Tam giác biết ba cạnh

Gọi ba cạnh là $a \le b \le c$, nửa chu vi là $p = \dfrac{a+b+c}{2}$, diện tích là $S$.

| Cần | Công thức |
|---|---|
| Có phải ba cạnh của tam giác không | $a + b > c$ |
| Vuông, nhọn, tù | so $a^2 + b^2$ với $c^2$: bằng là vuông, lớn hơn là nhọn, nhỏ hơn là tù |
| Diện tích (Heron) | $S = \sqrt{p(p-a)(p-b)(p-c)}$ |
| Chiều cao hạ xuống cạnh $a$ | $\dfrac{2S}{a}$ |
| Trung tuyến tới cạnh $a$ | $\dfrac{\sqrt{2b^2 + 2c^2 - a^2}}{2}$ |
| Bán kính đường tròn nội tiếp | $r = \dfrac{S}{p}$ |
| Bán kính đường tròn ngoại tiếp | $R = \dfrac{abc}{4S}$ |

```text
Nhập:
5 3 4

In ra:
vuong
6.00
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long canh[3];
    cin >> canh[0] >> canh[1] >> canh[2];
    sort(canh, canh + 3);
    long long a = canh[0], b = canh[1], c = canh[2];     // c là cạnh dài nhất
    if (a + b <= c) {
        cout << "khong phai tam giac";
        return 0;
    }

    // Chỉ dùng số nguyên để so sánh, không lấy căn
    if (a * a + b * b == c * c) {
        cout << "vuong\n";
    } else if (a * a + b * b > c * c) {
        cout << "nhon\n";
    } else {
        cout << "tu\n";
    }

    double p = (a + b + c) / 2.0;
    double dien_tich = sqrt(p * (p - a) * (p - b) * (p - c));
    cout << fixed << setprecision(2) << dien_tich;
    return 0;
}
```

Ba cạnh nguyên hay gặp của tam giác vuông: $(3, 4, 5)$, $(5, 12, 13)$, $(8, 15, 17)$, $(7, 24, 25)$, và mọi bộ có được khi nhân cả ba số với cùng một số.

## Phần chung của hai hình chữ nhật

Hai hình có cạnh song song với trục toạ độ, mỗi hình cho bằng góc dưới bên trái và góc trên bên phải. Phần chung cũng là một hình chữ nhật: cạnh trái của nó là cạnh trái nằm **xa về bên phải hơn**, cạnh phải của nó là cạnh phải nằm **xa về bên trái hơn**. Trên dưới cũng vậy.

Phần được phủ bởi ít nhất một hình bằng tổng hai diện tích trừ phần chung. Chương trình in diện tích phần chung, rồi diện tích được phủ:

```text
Nhập:
0 0 4 3
2 1 6 5

In ra:
4 24
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long x1, y1, x2, y2;        // hình thứ nhất
    long long u1, v1, u2, v2;        // hình thứ hai
    cin >> x1 >> y1 >> x2 >> y2;
    cin >> u1 >> v1 >> u2 >> v2;

    long long rong = min(x2, u2) - max(x1, u1);
    long long cao = min(y2, v2) - max(y1, v1);
    long long phan_chung = 0;
    if (rong > 0 && cao > 0) {       // phải xét cả hai: âm nhân âm ra số dương
        phan_chung = rong * cao;
    }

    long long hinh_1 = (x2 - x1) * (y2 - y1);
    long long hinh_2 = (u2 - u1) * (v2 - v1);
    cout << phan_chung << " " << hinh_1 + hinh_2 - phan_chung;
    return 0;
}
```

## Cắt, lát, sơn

| Bài toán | Đáp số |
|---|---|
| Cắt giấy $a \times b$ thành các ô vuông cạnh $k$, được nhiều nhất bao nhiêu ô (cạnh ô song song cạnh giấy) | `(a / k) * (b / k)` |
| Lát kín nền $a \times b$ bằng gạch vuông cạnh $k$, không cắt gạch (được thừa ra ngoài), cần ít nhất bao nhiêu viên | `((a + k - 1) / k) * ((b + k - 1) / k)` |
| Chia vừa hết hình $a \times b$ thành các ô vuông bằng nhau, to nhất | cạnh $g$ = ƯCLN của $a$ và $b$, có $\dfrac{ab}{g^2}$ ô |
| Lối đi rộng $d$ bao quanh bên ngoài vườn $a \times b$ | $(a + 2d)(b + 2d) - ab$ |
| Hai lối đi cắt ngang và cắt dọc vườn $a \times b$, rộng $c$ và $d$, phần đất còn lại | $(a - c)(b - d)$ |
| Số ô ở viền của bảng $m \times n$ ô (cả hai cạnh từ $2$ trở lên) | $2(m + n) - 4$ |

**Khối lập phương sơn màu.** Sơn sáu mặt của khối cạnh $n$ rồi cưa thành các khối cạnh $1$ (với $n \ge 2$):

| Số mặt có sơn | Số khối nhỏ | Với $n = 4$ |
|---|---|---|
| 3 (ở đỉnh) | $8$ | 8 |
| 2 (trên cạnh) | $12(n-2)$ | 24 |
| 1 (giữa mặt) | $6(n-2)^2$ | 24 |
| 0 (bên trong) | $(n-2)^3$ | 8 |
