---
title: Đồng dư, luỹ thừa nhanh và nghịch đảo
topic: Số học
summary: Tính luỹ thừa có số mũ khổng lồ rồi lấy dư, và chia trong đồng dư đúng cách.
keywords: modulo, power, pow mod, dong du, nghich dao modulo, fermat, nhan ma tran, fibonacci
problems: prob2lvlc probl4lvlb dpkhovstao
---
## Quy tắc tính trong đồng dư

Cộng, trừ, nhân đều lấy dư được ở mỗi bước. Phép chia thì **không**.

```cpp
const long long MOD = 1000000007;

long long add(long long a, long long b) { return (a + b) % MOD; }
long long sub(long long a, long long b) { return ((a - b) % MOD + MOD) % MOD; }
long long mul(long long a, long long b) { return a % MOD * (b % MOD) % MOD; }
```

Trong C++, `-3 % 5` bằng `-3`, không phải `2`. Vì thế phép trừ phải cộng thêm `MOD`. Kết quả âm trong một bài "lấy dư" gần như chắc chắn là do quên chỗ này.

## Luỹ thừa nhanh

$a^{13} = a^8 \cdot a^4 \cdot a^1$, vì $13 = 1101_2$. Bình phương liên tục và nhân vào những bit bằng $1$.

```cpp
long long power(long long a, long long b, long long mod) {
    long long result = 1 % mod;
    a %= mod;
    while (b > 0) {
        if (b & 1) result = result * a % mod;
        a = a * a % mod;
        b >>= 1;
    }
    return result;
}
```

Với $b = 10^{18}$ chỉ mất khoảng 60 vòng lặp. Nếu `mod` lớn hơn khoảng $3 \cdot 10^9$ thì `a * a` tràn `long long`, khi đó nhân bằng `__int128`: `(__int128)a * a % mod`.

## Chia trong đồng dư

Chia cho $a$ là nhân với nghịch đảo của $a$. Khi `mod` là số nguyên tố và $a$ không chia hết cho nó, định lý Fermat nhỏ cho ta

$$a^{-1} \equiv a^{\,mod - 2} \pmod{mod}$$

```cpp
long long divide(long long a, long long b) {
    return mul(a, power(b, MOD - 2, MOD));
}
```

Khi `mod` không nguyên tố thì dùng [Euclid mở rộng](/wiki/uoc-chung-lon-nhat/), và nghịch đảo chỉ tồn tại nếu $\gcd(a, mod) = 1$.

## Luỹ thừa ma trận

Dãy truy hồi như Fibonacci tính được số thứ $10^{18}$ nhờ cùng ý tưởng, chỉ thay phép nhân số bằng nhân ma trận:

$$\begin{pmatrix} F_{n+1} & F_n \\ F_n & F_{n-1} \end{pmatrix} = \begin{pmatrix} 1 & 1 \\ 1 & 0 \end{pmatrix}^n$$

```cpp
typedef vector<vector<long long>> Matrix;

Matrix multiply(const Matrix &a, const Matrix &b) {
    int n = a.size();
    Matrix c(n, vector<long long>(n));
    for (int i = 0; i < n; i++)
        for (int k = 0; k < n; k++)
            for (int j = 0; j < n; j++)
                c[i][j] = (c[i][j] + a[i][k] * b[k][j]) % MOD;
    return c;
}

long long fibonacci(long long n) {
    Matrix result = {{1, 0}, {0, 1}}, base = {{1, 1}, {1, 0}};
    for (; n > 0; n >>= 1) {
        if (n & 1) result = multiply(result, base);
        base = multiply(base, base);
    }
    return result[0][1];
}
```

Ma trận $k \times k$ thì mất $O(k^3 \log n)$.

## Tìm chu kỳ

Số dư của $a^n$ khi chia cho $m$ lặp lại sau nhiều nhất $m$ bước. Chữ số tận cùng của luỹ thừa có chu kỳ là ước của $4$. Khi $m$ nhỏ, tìm chu kỳ bằng vòng lặp nhiều khi nhanh hơn nghĩ công thức.
