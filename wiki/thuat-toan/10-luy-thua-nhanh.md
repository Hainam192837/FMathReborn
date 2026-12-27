---
title: Đồng dư, luỹ thừa nhanh và nghịch đảo
topic: Số học
summary: Tính luỹ thừa có số mũ khổng lồ rồi lấy dư, và chia trong đồng dư đúng cách.
keywords: modulo, power, pow mod, dong du, nghich dao modulo, fermat, nhan ma tran, fibonacci
problems: prob2lvlc probl4lvlb dpkhovstao
---
## Quy tắc tính khi phải lấy dư

Đề thường yêu cầu "in kết quả chia lấy dư cho $10^9 + 7$". Khi cộng, trừ, nhân, bạn lấy dư được ở mỗi bước, kết quả cuối không đổi. Phép chia thì **không** làm vậy được.

```cpp
const long long MOD = 1000000007;

// Ba phép tính dưới đây coi a và b đã nằm trong khoảng từ 0 đến MOD - 1
long long tong = (a + b) % MOD;
long long hieu = (a - b + MOD) % MOD;     // cộng thêm MOD để không bị âm
long long tich = a * b % MOD;
```

Trong C++, `-3 % 5` bằng `-3`, không phải `2`. Vì thế phép trừ phải cộng thêm `MOD`. Kết quả âm trong một bài "lấy dư" gần như chắc chắn là do quên chỗ này.

## Luỹ thừa nhanh

Tính $a^b$ bằng cách nhân $b$ lần thì quá chậm khi $b = 10^{18}$. Cách nhanh hơn dựa trên hai nhận xét:

- $b$ chẵn: $a^b = (a^2)^{b/2}$, số mũ giảm một nửa.
- $b$ lẻ: lấy ra một thừa số $a$, phần còn lại có số mũ chẵn.

```text
Nhập:
3 13 1000000007

In ra:
1594323
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// Tính a mũ b, chia lấy dư cho mod
long long luy_thua(long long a, long long b, long long mod) {
    long long ket_qua = 1;
    a = a % mod;
    while (b > 0) {
        if (b % 2 == 1) {
            ket_qua = ket_qua * a % mod;    // b lẻ: nhân một thừa số a vào kết quả
        }
        a = a * a % mod;                    // bình phương a
        b = b / 2;                          // số mũ giảm một nửa
    }
    return ket_qua % mod;
}

int main() {
    long long a, b, mod;
    cin >> a >> b >> mod;
    cout << luy_thua(a, b, mod);
    return 0;
}
```

Chạy tay với $3^{13}$:

| `b` | `b` lẻ thì nhân `a` vào `ket_qua` | `a` sau khi bình phương |
|---|---|---|
| 13 | $1 \cdot 3 = 3$ | $3^2 = 9$ |
| 6 | chẵn, giữ nguyên 3 | $9^2 = 81$ |
| 3 | $3 \cdot 81 = 243$ | $81^2 = 6561$ |
| 1 | $243 \cdot 6561 = 1594323$ | |

Với $b = 10^{18}$ chỉ mất khoảng 60 vòng lặp. Nếu `mod` lớn hơn khoảng $3 \cdot 10^9$ thì `a * a` tràn `long long`, khi đó nhân bằng `__int128`: `(__int128)a * a % mod`.

## Chia khi phải lấy dư

Chia cho $b$ được thay bằng nhân với **nghịch đảo** của $b$, tức là số mà nhân với $b$ thì dư $1$. Khi `mod` là số nguyên tố và $b$ không chia hết cho nó, định lý Fermat nhỏ cho biết nghịch đảo của $b$ chính là $b^{\,mod - 2}$:

```cpp
// Tính a / b, chia lấy dư cho MOD (MOD là số nguyên tố)
long long chia(long long a, long long b) {
    long long nghich_dao = luy_thua(b, MOD - 2, MOD);
    return a % MOD * nghich_dao % MOD;
}
```

Ví dụ với `MOD` bằng $7$: nghịch đảo của $3$ là $5$, vì $3 \cdot 5 = 15$ chia $7$ dư $1$. Muốn tính $6 / 3$ thì lấy $6 \cdot 5 = 30$, chia $7$ dư $2$. Đúng bằng $6 / 3$.

Khi `mod` không nguyên tố thì dùng [Euclid mở rộng](/wiki/uoc-chung-lon-nhat/), và nghịch đảo chỉ tồn tại nếu $b$ và `mod` không có ước chung nào lớn hơn $1$.

## Luỹ thừa ma trận

Tính số Fibonacci thứ $10^{18}$ cũng bằng ý tưởng đó, chỉ thay phép nhân hai số bằng phép nhân hai bảng $2 \times 2$. Ở đây $F_1 = F_2 = 1$, và

$$\begin{pmatrix} F_{n+1} & F_n \\ F_n & F_{n-1} \end{pmatrix} = \begin{pmatrix} 1 & 1 \\ 1 & 0 \end{pmatrix}^n$$

```text
Nhập:
10

In ra:
55
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;

struct Bang {
    long long o[2][2];       // bảng 2 hàng, 2 cột
};

// Nhân hai bảng: hàng của A nhân với cột của B
Bang nhan(Bang A, Bang B) {
    Bang C;
    for (int i = 0; i < 2; i++) {
        for (int j = 0; j < 2; j++) {
            C.o[i][j] = 0;
            for (int k = 0; k < 2; k++) {
                C.o[i][j] = (C.o[i][j] + A.o[i][k] * B.o[k][j]) % MOD;
            }
        }
    }
    return C;
}

long long fibonacci(long long n) {
    Bang ket_qua;                 // bảng đơn vị, đóng vai trò của số 1
    ket_qua.o[0][0] = 1;
    ket_qua.o[0][1] = 0;
    ket_qua.o[1][0] = 0;
    ket_qua.o[1][1] = 1;

    Bang a;                       // bảng cần tính luỹ thừa
    a.o[0][0] = 1;
    a.o[0][1] = 1;
    a.o[1][0] = 1;
    a.o[1][1] = 0;

    while (n > 0) {               // y hệt hàm luy_thua ở trên
        if (n % 2 == 1) {
            ket_qua = nhan(ket_qua, a);
        }
        a = nhan(a, a);
        n = n / 2;
    }
    return ket_qua.o[0][1];
}

int main() {
    long long n;
    cin >> n;
    cout << fibonacci(n);
    return 0;
}
```

Bảng $k \times k$ thì mất $O(k^3 \log n)$.

## Tìm chu kỳ

Số dư của $a^n$ khi chia cho $m$ lặp lại sau nhiều nhất $m$ bước. Ví dụ chữ số tận cùng của $2^n$ là $2, 4, 8, 6$ rồi quay lại $2$. Khi $m$ nhỏ, tìm chu kỳ bằng vòng lặp nhiều khi nhanh hơn nghĩ công thức.
