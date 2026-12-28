---
title: Công thức tính tổng
topic: Số và dãy số
summary: Những tổng nên thuộc, và cách cộng mọi cặp, mọi đoạn con mà không cần hai vòng lặp.
keywords: tong day so, cap so cong, cap so nhan, tong binh phuong, tong lap phuong, gauss, dong gop, sum, series
problems: hsg12bp23a hsg9dl22a fmquanbai hsg9vt16a hsg12hnam11a hsg12tg22a hsg9qt22d
---
Cộng từ $1$ đến $n$ bằng vòng lặp thì với $n = 10^{18}$ máy phải chạy hơn 30 năm. Có công thức thì chỉ mất vài phép tính.

## Những tổng nên thuộc

| Tổng | Công thức | Với $n = 4$ |
|---|---|---|
| $1 + 2 + 3 + \dots + n$ | $\dfrac{n(n+1)}{2}$ | 10 |
| $1 + 3 + 5 + \dots + (2n - 1)$ | $n^2$ | 16 |
| $2 + 4 + 6 + \dots + 2n$ | $n(n+1)$ | 20 |
| $1^2 + 2^2 + 3^2 + \dots + n^2$ | $\dfrac{n(n+1)(2n+1)}{6}$ | 30 |
| $1^3 + 2^3 + 3^3 + \dots + n^3$ | $\left(\dfrac{n(n+1)}{2}\right)^2$ | 100 |
| $1 \cdot 2 + 2 \cdot 3 + \dots + n(n+1)$ | $\dfrac{n(n+1)(n+2)}{3}$ | 40 |
| $1 + 2 + 4 + \dots + 2^n$ | $2^{n+1} - 1$ | 31 |
| $\dfrac{1}{1 \cdot 2} + \dfrac{1}{2 \cdot 3} + \dots + \dfrac{1}{n(n+1)}$ | $\dfrac{n}{n+1}$ | $\dfrac{4}{5}$ |

Quên công thức đầu tiên thì viết tổng hai lần, một lần xuôi và một lần ngược, rồi cộng từng cột. Có $n$ cột, cột nào cũng bằng $n + 1$. Vậy hai lần tổng là $n(n+1)$.

Muốn cộng từ $a$ đến $b$ thì lấy tổng đến $b$ trừ tổng đến $a - 1$.

Coi chừng tràn: tổng từ $1$ đến $n$ vượt `int` từ $n = 65536$, tổng các lập phương vượt `long long` từ $n = 77936$.

## Cấp số cộng và cấp số nhân

**Cấp số cộng** là dãy mà mỗi số hơn số trước một lượng $d$ không đổi. Gọi số đầu là $u$, số cuối là $v$:

- dãy có $\dfrac{v - u}{d} + 1$ số
- tổng bằng số đầu cộng số cuối, nhân với số lượng số, rồi chia $2$

**Cấp số nhân** là dãy mà mỗi số gấp số trước $q$ lần. Tổng của $k$ số, bắt đầu từ $u$, là $u \cdot \dfrac{q^k - 1}{q - 1}$ (khi $q \ne 1$).

Ví dụ: tính tổng các số từ $a$ đến $b$ chia hết cho $k$, với $1 \le a \le b \le 10^9$. Chúng là một cấp số cộng có $d = k$, nên chỉ cần tìm số đầu và số cuối.

```text
Nhập:
10 30 7

In ra:
63
```

Đó là $14 + 21 + 28 = 63$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long a, b, k;
    cin >> a >> b >> k;
    long long dau = (a + k - 1) / k * k;     // bội đầu tiên của k, không nhỏ hơn a
    long long cuoi = b / k * k;              // bội cuối cùng của k, không lớn hơn b
    if (dau > cuoi) {
        cout << 0;                           // từ a đến b không có bội nào
        return 0;
    }

    long long so_luong = (cuoi - dau) / k + 1;
    cout << (dau + cuoi) * so_luong / 2;
    return 0;
}
```

## Khi phải lấy dư

Đề cho $n$ đến $10^{18}$ và bắt in kết quả chia lấy dư cho $10^9 + 7$. Lấy dư trước rồi mới chia cho $2$ hay cho $6$ thì **sai**. Hãy chia trước:

- Trong hai số liền nhau $n$ và $n + 1$ luôn có một số chẵn. Chia số đó cho $2$.
- Trong ba thừa số $n$, $n + 1$, $2n + 1$ luôn có một số chia hết cho $3$. Chia số đó cho $3$.

Chương trình này in tổng từ $1$ đến $n$, rồi tổng các bình phương từ $1^2$ đến $n^2$:

```text
Nhập:
1000000000000000000

In ra:
1225
40425
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;

int main() {
    long long n;
    cin >> n;
    long long x = n;
    long long y = n + 1;
    long long z = 2 * n + 1;

    // Bước 1: chia cho 2. Sau bước này x * y chính là 1 + 2 + ... + n
    if (x % 2 == 0) {
        x = x / 2;
    } else {
        y = y / 2;
    }
    cout << (x % MOD) * (y % MOD) % MOD << "\n";

    // Bước 2: chia tiếp cho 3. Sau bước này x * y * z là tổng các bình phương
    if (x % 3 == 0) {
        x = x / 3;
    } else if (y % 3 == 0) {
        y = y / 3;
    } else {
        z = z / 3;
    }
    cout << (x % MOD) * (y % MOD) % MOD * (z % MOD) % MOD;
    return 0;
}
```

Không tách được như vậy thì thay phép chia bằng phép nhân với [nghịch đảo](/wiki/luy-thua-nhanh/).

## Tổng của mọi cặp

Cho $n$ số ($n$ đến $2 \cdot 10^5$, mỗi số không quá $10^4$). Xét mọi cặp $(i, j)$ với $i < j$. Tính tổng các tích $a_i \cdot a_j$, và tổng các khoảng cách giữa $a_i$ và $a_j$ (lấy số lớn trừ số bé). Hai vòng lặp thì mất $O(n^2)$, nhưng có cách nhanh hơn nhiều:

- **Tổng các tích.** Gọi $S$ là tổng các số, $T$ là tổng các bình phương. Khi nhân $S$ với chính nó, mỗi tích $a_i \cdot a_j$ xuất hiện hai lần, còn mỗi $a_i^2$ xuất hiện một lần. Vậy đáp số là $\dfrac{S^2 - T}{2}$.
- **Tổng khoảng cách.** Sắp xếp tăng dần. Số đứng thứ $i$ được cộng vào $i - 1$ lần (khi nó là số lớn), và bị trừ đi $n - i$ lần (khi nó là số bé).

```text
Nhập:
4
6 1 10 3

In ra:
127 30
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[200005];

int main() {
    int n;
    cin >> n;
    long long tong = 0;
    long long tong_binh_phuong = 0;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        tong += a[i];
        tong_binh_phuong += a[i] * a[i];
    }
    cout << (tong * tong - tong_binh_phuong) / 2 << " ";

    sort(a + 1, a + n + 1);
    long long tong_khoang_cach = 0;
    for (int i = 1; i <= n; i++) {
        long long so_lan_cong = i - 1;       // số các số đứng trước a[i]
        long long so_lan_tru = n - i;        // số các số đứng sau a[i]
        tong_khoang_cach += a[i] * (so_lan_cong - so_lan_tru);
    }
    cout << tong_khoang_cach;
    return 0;
}
```

## Tổng của mọi đoạn con

Cho dãy $n$ số. Lấy tổng của từng đoạn liên tiếp rồi cộng tất cả lại. Với dãy $1, 2, 3$ thì sáu đoạn có tổng là $1, 2, 3, 3, 5, 6$, cộng lại được $20$.

Đừng hỏi mỗi đoạn có tổng bao nhiêu. Hãy hỏi **mỗi số được cộng bao nhiêu lần**. Đoạn chứa $a_i$ có đầu trái là một trong $i$ vị trí từ $1$ đến $i$, đầu phải là một trong $n - i + 1$ vị trí từ $i$ đến $n$. Vậy $a_i$ được cộng $i \cdot (n - i + 1)$ lần.

```text
Nhập:
3
1 2 3

In ra:
20
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    long long dap_an = 0;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        long long so_lan = i * (n - i + 1);      // số đoạn có chứa vị trí i
        dap_an += x * so_lan;
    }
    cout << dap_an;
    return 0;
}
```

Cách nghĩ này dùng được cho rất nhiều bài "tổng của tất cả": đổi từ duyệt từng nhóm sang đếm số lần góp mặt của từng phần tử.

## Tổng các thương

Tính $\lfloor n/1 \rfloor + \lfloor n/2 \rfloor + \dots + \lfloor n/n \rfloor$ với $n$ đến $10^{12}$. Tổng này cũng chính là tổng số ước của mọi số từ $1$ đến $n$.

Nhiều thương bằng nhau và đứng liền nhau. Với $n = 10$:

| Chia cho | Thương |
|---|---|
| 1 | 10 |
| 2 | 5 |
| 3 | 3 |
| 4 đến 5 | 2 |
| 6 đến 10 | 1 |

Tính gộp từng nhóm. Nếu thương là $t$ thì vị trí cuối cùng còn cho thương $t$ là $\lfloor n / t \rfloor$. Chỉ có khoảng $2\sqrt n$ nhóm.

```text
Nhập:
10

In ra:
27
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    long long tong = 0;
    long long dau = 1;                          // vị trí đầu của nhóm đang xét
    while (dau <= n) {
        long long thuong = n / dau;
        long long cuoi = n / thuong;            // vị trí cuối của nhóm
        tong += thuong * (cuoi - dau + 1);
        dau = cuoi + 1;
    }
    cout << tong;
    return 0;
}
```
