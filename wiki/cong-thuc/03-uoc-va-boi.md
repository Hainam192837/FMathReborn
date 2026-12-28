---
title: Công thức về ước và bội
topic: Số và dãy số
summary: Số ước, tổng ước, phi Euler, số mũ trong giai thừa, và những nhận xét giúp đoán ra đáp số.
keywords: so uoc, tong uoc, tich uoc, phi euler, nguyen to cung nhau, legendre, giai thua, so chinh phuong, frobenius, divisor, totient
problems: hsg9dt17a hsg9na22a hsg12dna21d hsg9na23a hsg11nb22a hsg12hnam21a
---
Hầu hết công thức ở đây bắt đầu từ việc [phân tích $n$ ra thừa số nguyên tố](/wiki/so-nguyen-to/):

$$n = p_1^{k_1} \cdot p_2^{k_2} \cdot p_3^{k_3} \cdots$$

## Bảng công thức

Cột cuối lấy ví dụ $12 = 2^2 \cdot 3^1$.

| Cần tìm | Công thức | Với $n = 12$ |
|---|---|---|
| Số ước | $(k_1 + 1)(k_2 + 1)\cdots$ | $3 \cdot 2 = 6$ |
| Tổng các ước | $\dfrac{p_1^{k_1 + 1} - 1}{p_1 - 1} \cdot \dfrac{p_2^{k_2 + 1} - 1}{p_2 - 1} \cdots$ | $7 \cdot 4 = 28$ |
| Tích các ước | $n$ mũ một nửa số ước | $12^3 = 1728$ |
| Phi Euler $\varphi(n)$: từ $1$ đến $n$ có bao nhiêu số nguyên tố cùng nhau với $n$ | $n \cdot \left(1 - \dfrac{1}{p_1}\right)\left(1 - \dfrac{1}{p_2}\right)\cdots$ | 4 (là 1, 5, 7, 11) |
| Tổng của các số đó, khi $n \ge 2$ | $\dfrac{n \cdot \varphi(n)}{2}$ | 24 |
| Số cặp $(x, y)$ có thứ tự mà BCNN bằng $n$ | $(2k_1 + 1)(2k_2 + 1)\cdots$ | $5 \cdot 3 = 15$ |

Hai số **nguyên tố cùng nhau** khi ước chung lớn nhất của chúng bằng $1$.

Chương trình này in số ước, tổng các ước và phi Euler, với $n$ đến $10^{12}$:

```text
Nhập:
12

In ra:
6 28 4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    long long so_uoc = 1;
    long long tong_uoc = 1;
    long long phi = n;

    long long con_lai = n;                      // phần chưa phân tích xong
    for (long long p = 2; p * p <= con_lai; p++) {
        if (con_lai % p == 0) {                 // p là một thừa số nguyên tố
            int so_mu = 0;
            long long tong = 1;                 // sẽ là 1 + p + p^2 + ... + p^so_mu
            while (con_lai % p == 0) {
                con_lai = con_lai / p;
                so_mu++;
                tong = tong * p + 1;
            }
            so_uoc = so_uoc * (so_mu + 1);
            tong_uoc = tong_uoc * tong;
            phi = phi / p * (p - 1);            // nhân với 1 - 1/p
        }
    }
    if (con_lai > 1) {                          // còn một số nguyên tố, số mũ là 1
        so_uoc = so_uoc * 2;
        tong_uoc = tong_uoc * (con_lai + 1);
        phi = phi / con_lai * (con_lai - 1);
    }
    cout << so_uoc << " " << tong_uoc << " " << phi;
    return 0;
}
```

## Nhận xét đáng nhớ

- Chỉ **số chính phương** mới có số ước là số lẻ. Các ước đi thành từng cặp $i$ và $n / i$, riêng $\sqrt n$ đứng một mình.
- Có đúng $2$ ước: số nguyên tố. Có đúng $3$ ước: bình phương của số nguyên tố.
- **Bật tắt đèn.** Có $n$ đèn đang tắt. Lượt thứ $i$ bấm công tắc của các đèn có số chia hết cho $i$. Sau $n$ lượt, đèn còn sáng là đèn mang số chính phương, tất cả có $\lfloor \sqrt n \rfloor$ đèn.
- $n$ là số chính phương khi mọi số mũ $k_1, k_2, \dots$ đều chẵn. Muốn nhân $n$ với số nhỏ nhất để thành số chính phương thì nhân với mọi thừa số có số mũ lẻ. Ví dụ $12 = 2^2 \cdot 3$ thì nhân với $3$, được $36$.
- Tích của ƯCLN và BCNN của hai số dương $a, b$ bằng $a \cdot b$.
- **Hai loại tiền.** Có hai loại tờ tiền $a$ và $b$ đồng, đều lớn hơn $1$ và nguyên tố cùng nhau. Số tiền lớn nhất **không** trả được là $ab - a - b$, và có đúng $\dfrac{(a - 1)(b - 1)}{2}$ số tiền không trả được. Với $3$ và $5$ đồng thì đó là $1, 2, 4, 7$.

## Cùng số dư thì nhìn vào hiệu

Hai số chia cho $k$ có cùng số dư khi và chỉ khi **hiệu** của chúng chia hết cho $k$.

Đề hay gặp: cho $n$ số, tìm $k$ lớn nhất để mọi số chia cho $k$ có cùng số dư. Lấy ƯCLN của các hiệu là xong:

```text
Nhập:
3
17 29 47

In ra:
6
```

Cả ba số chia $6$ đều dư $5$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long dau_tien;
    cin >> n >> dau_tien;
    long long k = 0;                             // ƯCLN của 0 và x là x
    for (int i = 2; i <= n; i++) {
        long long x;
        cin >> x;
        k = __gcd(k, abs(x - dau_tien));         // chỉ cần hiệu với số đầu tiên
    }
    cout << k;
    return 0;
}
```

In ra $0$ nghĩa là mọi số bằng nhau, khi đó $k$ nào cũng được.

## Giai thừa chia hết đến đâu

Trong $n!$, số mũ của số nguyên tố $p$ là

$$\left\lfloor \frac{n}{p} \right\rfloor + \left\lfloor \frac{n}{p^2} \right\rfloor + \left\lfloor \frac{n}{p^3} \right\rfloor + \dots$$

Mỗi bội của $p$ góp một thừa số $p$, mỗi bội của $p^2$ góp thêm một thừa số nữa, và cứ thế.

Ví dụ: cho $n$ và $k$, tìm số $e$ lớn nhất để $n!$ chia hết cho $k^e$. Phân tích $k$. Nếu $p$ có số mũ $m$ trong $k$ thì mỗi lần chia cho $k$ dùng hết $m$ thừa số $p$. Thừa số nào hết trước thì nó quyết định đáp số.

```text
Nhập:
10 12

In ra:
4
```

Vì $10!$ có $2^8$ và $3^4$, còn $12 = 2^2 \cdot 3$, nên số $2$ đủ cho $8 / 2 = 4$ lần, số $3$ cũng đủ cho $4$ lần.

```cpp
#include <bits/stdc++.h>
using namespace std;

// Số mũ của số nguyên tố p trong n!
long long so_mu_trong_giai_thua(long long n, long long p) {
    long long so_mu = 0;
    while (n > 0) {
        n = n / p;                  // lần lượt là n/p, n/p^2, n/p^3, ...
        so_mu += n;
    }
    return so_mu;
}

int main() {
    long long n, k;
    cin >> n >> k;
    long long dap_an = LLONG_MAX;
    for (long long p = 2; p * p <= k; p++) {
        int m = 0;                  // số mũ của p trong k
        while (k % p == 0) {
            k = k / p;
            m++;
        }
        if (m > 0) {
            dap_an = min(dap_an, so_mu_trong_giai_thua(n, p) / m);
        }
    }
    if (k > 1) {                    // còn lại một số nguyên tố, số mũ là 1
        dap_an = min(dap_an, so_mu_trong_giai_thua(n, k));
    }
    cout << dap_an;
    return 0;
}
```

Số chữ số $0$ ở cuối của $n!$ là trường hợp $k = 10$. Ở đó chỉ cần đếm số $5$, vì số $2$ lúc nào cũng nhiều hơn.
