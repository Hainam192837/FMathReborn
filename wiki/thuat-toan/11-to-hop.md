---
title: Tổ hợp và đếm
topic: Số học
summary: Tính C(n, k) theo ba cách tuỳ giới hạn, chia kẹo Euler và bù trừ.
keywords: combinatorics, to hop, chinh hop, hoan vi, giai thua, chia keo, bu tru, catalan
problems: probl4lvlb capsodacbi
---
$C(n, k)$ là số cách chọn $k$ phần tử từ $n$ phần tử, không kể thứ tự. Ví dụ $C(4, 2) = 6$: từ bốn bạn A, B, C, D chọn được AB, AC, AD, BC, BD, CD.

$$C(n, k) = \frac{n!}{k!\,(n-k)!}$$

## Cách 1: tam giác Pascal, khi n không quá 5000

Xét phần tử cuối cùng. Nếu chọn nó thì còn phải chọn $k - 1$ phần tử trong $n - 1$ phần tử kia. Nếu không chọn thì phải chọn đủ $k$ phần tử trong $n - 1$ phần tử kia. Vậy

$$C(n, k) = C(n-1, k-1) + C(n-1, k)$$

```text
Nhập:
5 2

In ra:
10
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const int MOD = 1000000007;
int C[5005][5005];            // C[i][j] = số cách chọn j phần tử từ i phần tử

int main() {
    int n, k;
    cin >> n >> k;
    for (int i = 0; i <= n; i++) {
        C[i][0] = 1;          // không chọn gì: đúng một cách
        for (int j = 1; j <= i; j++) {
            C[i][j] = (C[i - 1][j - 1] + C[i - 1][j]) % MOD;
        }
    }
    cout << C[n][k];
    return 0;
}
```

Không có phép chia nên cách này dùng được với mọi `MOD`. Để kiểu `int` là đủ: hai số nhỏ hơn $10^9 + 7$ cộng lại vẫn vừa `int`, và cả bảng tốn 100 MB thay vì 200 MB.

## Cách 2: giai thừa, khi n lớn và phải lấy dư

Tính sẵn các giai thừa rồi dùng thẳng công thức. Vì phải lấy dư nên chia cho $k!\,(n-k)!$ được thay bằng nhân với nghịch đảo, xem [luỹ thừa nhanh](/wiki/luy-thua-nhanh/). Điều kiện: `MOD` là số nguyên tố lớn hơn $n$.

```text
Nhập:
2
5 2
1000000 500000

In ra:
10
996692777
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;
const int MAX = 1000000;
long long giai_thua[MAX + 5];     // giai_thua[i] = 1 * 2 * ... * i

// Tính a mũ b, chia lấy dư cho MOD
long long luy_thua(long long a, long long b) {
    long long ket_qua = 1;
    while (b > 0) {
        if (b % 2 == 1) {
            ket_qua = ket_qua * a % MOD;
        }
        a = a * a % MOD;
        b = b / 2;
    }
    return ket_qua;
}

long long to_hop(int n, int k) {
    if (k < 0 || k > n) {
        return 0;                 // không thể chọn
    }
    long long tu = giai_thua[n];
    long long mau = giai_thua[k] * giai_thua[n - k] % MOD;
    return tu * luy_thua(mau, MOD - 2) % MOD;     // tử nhân nghịch đảo của mẫu
}

int main() {
    giai_thua[0] = 1;
    for (int i = 1; i <= MAX; i++) {
        giai_thua[i] = giai_thua[i - 1] * i % MOD;
    }

    int q;
    cin >> q;
    for (int lan = 1; lan <= q; lan++) {
        int n, k;
        cin >> n >> k;
        cout << to_hop(n, k) << "\n";
    }
    return 0;
}
```

Mỗi lần gọi `to_hop` chỉ mất vài chục phép nhân, đủ nhanh cho vài trăm nghìn câu hỏi.

## Cách 3: nhân dần, khi đề không lấy dư

```text
Nhập:
40 20

In ra:
137846528820
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long to_hop(int n, int k) {
    if (k > n - k) {
        k = n - k;                // C(n, k) = C(n, n - k), lấy số nhỏ hơn cho nhanh
    }
    long long ket_qua = 1;
    for (int i = 1; i <= k; i++) {
        ket_qua = ket_qua * (n - k + i) / i;
    }
    return ket_qua;
}

int main() {
    int n, k;
    cin >> n >> k;
    cout << to_hop(n, k);
    return 0;
}
```

Phép chia luôn hết, vì sau bước $i$ biến `ket_qua` đúng bằng $C(n-k+i,\ i)$. `long long` chứa được mọi $C(n, k)$ tới $n = 61$ theo cách tính này.

## Các công thức hay gặp

| Đếm | Kết quả |
|---|---|
| Số cặp trong $n$ phần tử | $n(n-1)/2$ |
| Số đoạn con khác rỗng của dãy dài $n$ | $n(n+1)/2$ |
| Số tập con của $n$ phần tử | $2^n$ |
| Xếp $n$ phần tử, có loại lặp $a, b, \dots$ lần | $\dfrac{n!}{a!\,b!\cdots}$ |
| Chia $n$ viên kẹo giống nhau cho $k$ bạn, có thể có bạn không được viên nào | $C(n+k-1,\ k-1)$ |
| Như trên nhưng bạn nào cũng có ít nhất một viên | $C(n-1,\ k-1)$ |
| Số dãy ngoặc đúng có $n$ cặp (số Catalan) | $\dfrac{C(2n,\ n)}{n+1}$ |

Đếm hình trên lưới, đếm cặp theo nhóm và nhiều công thức khác nằm ở trang [công thức đếm](/wiki/cong-thuc-dem/).

## Bù trừ

Đếm các số từ $1$ đến $n$ chia hết cho $a$ **hoặc** cho $b$: cộng hai loại lại, rồi bỏ đi phần bị tính hai lần. Phần đó là các số chia hết cho cả $a$ và $b$, tức chia hết cho bội chung nhỏ nhất của chúng.

```text
Nhập:
20 4 6

In ra:
7
```

Bảy số đó là $4, 6, 8, 12, 16, 18, 20$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n, a, b;
    cin >> n >> a >> b;
    long long bcnn = a / __gcd(a, b) * b;

    long long chia_het_a = n / a;           // số các số chia hết cho a
    long long chia_het_b = n / b;           // số các số chia hết cho b
    long long chia_het_ca_hai = n / bcnn;   // các số này vừa được đếm hai lần
    cout << chia_het_a + chia_het_b - chia_het_ca_hai;
    return 0;
}
```

Có nhiều điều kiện thì duyệt mọi tập con của các điều kiện: tập có số lẻ điều kiện thì cộng, số chẵn thì trừ.

Khi đề hỏi "ít nhất một", đếm phần ngược lại ("không có cái nào") thường dễ hơn nhiều.
