---
title: Chữ số và dấu hiệu chia hết
topic: Số và dãy số
summary: Tách chữ số, dấu hiệu chia hết, chữ số tận cùng của luỹ thừa, và đếm chữ số khi viết từ 1 đến n.
keywords: chu so tan cung, dau hieu chia het, tong chu so, danh so trang sach, lam tron len, boi so, digit
problems: hsg9vp20a hsg12hcm20a hsg9qt22a fmtancung hsg11tng21c hsg9hn07a
---
## Lấy từng chữ số

| Cần | Viết | Với `n = 4719` |
|---|---|---|
| Chữ số hàng đơn vị | `n % 10` | 9 |
| Chữ số hàng chục | `n / 10 % 10` | 1 |
| Chữ số hàng trăm | `n / 100 % 10` | 7 |
| Hai chữ số cuối | `n % 100` | 19 |
| Bỏ chữ số hàng đơn vị | `n / 10` | 471 |
| Viết thêm chữ số `c` vào cuối | `n * 10 + c` | 47195 khi `c = 5` |

Số có nhiều hơn 18 chữ số thì đọc vào xâu, mỗi ký tự `c` cho chữ số `c - '0'`.

## Dấu hiệu chia hết

| Chia hết cho | Chỉ cần xét |
|---|---|
| 2, 5, 10 | chữ số cuối |
| 4, 25, 100 | hai chữ số cuối |
| 8, 125 | ba chữ số cuối |
| 3, 9 | tổng các chữ số |
| 11 | tổng các chữ số ở vị trí lẻ trừ tổng các chữ số ở vị trí chẵn |

Chia hết cho $6$ nghĩa là chia hết cho cả $2$ và $3$. Tách như vậy chỉ đúng khi hai số không có ước chung nào lớn hơn $1$: số $12$ chia hết cho cả $2$ và $4$ nhưng không chia hết cho $8$.

Với một số chia bất kỳ, tính luôn [số dư của số dài](/wiki/so-lon/), không cần dấu hiệu nào.

## Tổng các chữ số

Một số và tổng các chữ số của nó có **cùng số dư** khi chia cho $9$. Ví dụ $4719$ có tổng các chữ số là $21$, cả hai chia $9$ đều dư $3$. Từ đó suy ra:

- Đổi chỗ các chữ số thì số dư khi chia cho $9$ không đổi. Vì vậy hiệu của một số và số viết ngược của nó luôn chia hết cho $9$.
- Cộng các chữ số, rồi lại cộng các chữ số của kết quả, tới khi còn một chữ số: $4719 \to 21 \to 3$. Với $n \ge 1$, kết quả cuối cùng là `(n - 1) % 9 + 1`.

## Chữ số tận cùng của luỹ thừa

Chữ số cuối của $a^b$ chỉ phụ thuộc chữ số cuối của $a$, và lặp lại theo chu kỳ:

| Chữ số cuối của $a$ | Chữ số cuối của $a^1, a^2, a^3, a^4, a^5, \dots$ |
|---|---|
| 0, 1, 5, 6 | giữ nguyên mãi |
| 2 | 2, 4, 8, 6, 2, … |
| 3 | 3, 9, 7, 1, 3, … |
| 4 | 4, 6, 4, 6, 4, … |
| 7 | 7, 9, 3, 1, 7, … |
| 8 | 8, 4, 2, 6, 8, … |
| 9 | 9, 1, 9, 1, 9, … |

Dãy nào cũng lặp lại sau $4$ bước. Vậy chỉ cần nhân `b % 4` lần, và khi `b % 4` bằng $0$ thì nhân $4$ lần. Nhờ thế, $a$ và $b$ dài hàng nghìn chữ số cũng làm được (với $b \ge 1$):

```text
Nhập:
7 2026

In ra:
9
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    string a, b;
    cin >> a >> b;
    int cuoi_cua_a = a[a.size() - 1] - '0';

    // Số dư của b khi chia cho 4
    int du = 0;
    for (char c : b) {
        int chu_so = c - '0';
        du = (du * 10 + chu_so) % 4;
    }
    if (du == 0) {
        du = 4;                              // đi trọn một chu kỳ
    }

    int ket_qua = 1;
    for (int lan = 1; lan <= du; lan++) {
        ket_qua = ket_qua * cuoi_cua_a % 10;     // chỉ giữ chữ số cuối
    }
    cout << ket_qua;
    return 0;
}
```

Ở ví dụ, $2026$ chia $4$ dư $2$, nên chữ số cuối giống của $7^2 = 49$. Cần hai, ba chữ số cuối thì dùng [luỹ thừa nhanh](/wiki/luy-thua-nhanh/) với `mod` là $100$, $1000$.

## Đánh số trang sách

Viết liền nhau các số $1, 2, 3, \dots, n$ thì hết bao nhiêu chữ số? Có $9$ số một chữ số, $90$ số hai chữ số, $900$ số ba chữ số. Tổng quát, có $9 \cdot 10^{k-1}$ số có đúng $k$ chữ số. Cộng theo từng nhóm:

```text
Nhập:
120

In ra:
252
```

Sách $120$ trang cần $9 \cdot 1 + 90 \cdot 2 + 21 \cdot 3 = 252$ chữ số.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    long long tong = 0;
    long long dau = 1;                               // số đầu của nhóm: 1, 10, 100
    int so_chu_so = 1;
    while (dau <= n) {
        long long cuoi = min(n, dau * 10 - 1);       // số cuối của nhóm
        tong += (cuoi - dau + 1) * so_chu_so;
        dau = dau * 10;
        so_chu_so++;
    }
    cout << tong;
    return 0;
}
```

Chương trình chạy đúng tới $n = 10^{17}$.

## Một chữ số xuất hiện bao nhiêu lần

Khi viết các số từ $1$ đến $n$, chữ số $d$ (từ $1$ đến $9$) được viết bao nhiêu lần? Xét riêng từng hàng. Với hàng có giá trị $p$ ($1$, $10$, $100$, …), cắt $n$ thành ba phần: phần đứng trước, chữ số ở hàng đó, và phần đứng sau.

Ví dụ $n = 120$ và $d = 1$:

| Hàng | Trước | Chữ số | Sau | Số lần viết số 1 ở hàng này |
|---|---|---|---|---|
| Đơn vị | 12 | 0 | | $12 \cdot 1 = 12$ |
| Chục | 1 | 2 | 0 | $1 \cdot 10 + 10 = 20$ |
| Trăm | 0 | 1 | 20 | $0 \cdot 100 + 20 + 1 = 21$ |

Phần trước bằng bao nhiêu thì ở hàng này chữ số $d$ đã được viết trọn bấy nhiêu lượt, mỗi lượt $p$ lần. Sau đó xem chữ số ở hàng đang xét:

- lớn hơn $d$: thêm trọn một lượt, tức là $p$ lần
- bằng $d$: lượt cuối còn dở, thêm (phần sau + 1) lần
- nhỏ hơn $d$: không thêm gì

```text
Nhập:
120 1

In ra:
53
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n, d;
    cin >> n >> d;
    long long so_lan = 0;
    for (long long p = 1; p <= n; p = p * 10) {      // p = 1, 10, 100, ...
        long long truoc = n / p / 10;
        long long chu_so = n / p % 10;
        long long sau = n % p;

        so_lan += truoc * p;
        if (chu_so > d) {
            so_lan += p;
        } else if (chu_so == d) {
            so_lan += sau + 1;
        }
    }
    cout << so_lan;
    return 0;
}
```

Chương trình này cũng đúng tới $n = 10^{17}$. Muốn đếm từ $a$ đến $b$ thì lấy kết quả của $b$ trừ kết quả của $a - 1$.

## Làm tròn đến bội của k

Với `a` và `k` là số nguyên dương:

| Cần | Viết | Với `a = 17`, `k = 5` |
|---|---|---|
| Bội lớn nhất không vượt quá `a` | `a / k * k` | 15 |
| Bội nhỏ nhất không bé hơn `a` | `(a + k - 1) / k * k` | 20 |
| Số bội của `k` từ 1 đến `a` | `a / k` | 3 |
| Số chuyến xe `k` chỗ để chở hết `a` người | `(a + k - 1) / k` | 4 |
