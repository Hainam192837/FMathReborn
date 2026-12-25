---
title: Tổ hợp và đếm
topic: Số học
summary: Tính C(n, k) theo ba cách tuỳ giới hạn, chia kẹo Euler và bù trừ.
keywords: combinatorics, to hop, chinh hop, hoan vi, giai thua, chia keo, bu tru, catalan
problems: probl4lvlb capsodacbi
---
Số cách chọn $k$ phần tử từ $n$ phần tử, không kể thứ tự:

$$\binom{n}{k} = \frac{n!}{k!\,(n-k)!}$$

## Cách 1: tam giác Pascal, khi $n \le 5000$

$\binom{n}{k} = \binom{n-1}{k-1} + \binom{n-1}{k}$. Không cần phép chia, dùng được với mọi `mod`.

```cpp
for (int i = 0; i <= n; i++) {
    C[i][0] = 1;
    for (int j = 1; j <= i; j++)
        C[i][j] = (C[i - 1][j - 1] + C[i - 1][j]) % MOD;
}
```

Mảng `C` cần có giá trị ban đầu bằng $0$ để $\binom{i-1}{i} = 0$. Hãy khai báo nó kiểu `int`: hai số nhỏ hơn $10^9 + 7$ cộng lại vẫn vừa `int`, và bảng $5001 \times 5001$ chỉ tốn 100 MB thay vì 200 MB.

## Cách 2: giai thừa và nghịch đảo, khi $n \le 10^7$

Dùng khi `mod` là số nguyên tố lớn hơn $n$. Chuẩn bị một lần, sau đó mỗi câu hỏi mất $O(1)$. Hàm `power` lấy từ bài [luỹ thừa nhanh](/wiki/luy-thua-nhanh/).

```cpp
const int N = 1000000;
long long fact[N + 1], inv[N + 1];

void prepare() {
    fact[0] = 1;
    for (int i = 1; i <= N; i++) fact[i] = fact[i - 1] * i % MOD;
    inv[N] = power(fact[N], MOD - 2, MOD);
    for (int i = N; i > 0; i--) inv[i - 1] = inv[i] * i % MOD;
}

long long choose(int n, int k) {
    if (k < 0 || k > n) return 0;
    return fact[n] * inv[k] % MOD * inv[n - k] % MOD;
}
```

Chỉ gọi `power` một lần cho $N!$, các nghịch đảo còn lại suy ra bằng phép nhân.

## Cách 3: nhân dần, khi đề không lấy dư

```cpp
long long choose_small(int n, int k) {
    k = min(k, n - k);
    long long result = 1;
    for (int i = 1; i <= k; i++) result = result * (n - k + i) / i;
    return result;
}
```

Phép chia luôn hết, vì sau bước $i$ biến `result` đúng bằng $\binom{n-k+i}{i}$. `long long` chứa được mọi $\binom{n}{k}$ tới $n = 61$ theo cách tính này.

## Các công thức hay gặp

| Đếm | Kết quả |
|---|---|
| Số cặp trong $n$ phần tử | $n(n-1)/2$ |
| Số đoạn con khác rỗng của dãy dài $n$ | $n(n+1)/2$ |
| Số tập con của $n$ phần tử | $2^n$ |
| Xếp $n$ phần tử, có loại lặp $a, b, \dots$ lần | $\dfrac{n!}{a!\,b!\cdots}$ |
| Chia $n$ viên kẹo giống nhau cho $k$ bạn, có thể có bạn không được viên nào | $\binom{n+k-1}{k-1}$ |
| Như trên nhưng bạn nào cũng có ít nhất một viên | $\binom{n-1}{k-1}$ |
| Số dãy ngoặc đúng có $n$ cặp (số Catalan) | $\dfrac{1}{n+1}\binom{2n}{n}$ |

## Bù trừ

Đếm các số từ $1$ đến $n$ chia hết cho $a$ hoặc $b$: cộng hai loại, rồi bỏ phần bị tính hai lần.

$$\left\lfloor \frac{n}{a} \right\rfloor + \left\lfloor \frac{n}{b} \right\rfloor - \left\lfloor \frac{n}{\operatorname{lcm}(a, b)} \right\rfloor$$

Có nhiều điều kiện thì duyệt mọi tập con của các điều kiện: tập có số lẻ điều kiện thì cộng, số chẵn thì trừ.

Khi đề hỏi "ít nhất một", đếm phần ngược lại ("không có cái nào") thường dễ hơn nhiều.
