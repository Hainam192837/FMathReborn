---
title: Số nguyên tố và ước số
topic: Số học
summary: Kiểm tra nguyên tố, sàng Eratosthenes, phân tích thừa số và đếm ước.
keywords: sieve, sang nguyen to, eratosthenes, phan tich thua so, uoc so, tong uoc
problems: sophongphu vong1dtdtm probl3lvlb
---
## Kiểm tra một số

Nếu $n = a \cdot b$ thì một trong hai số không vượt quá $\sqrt n$. Chỉ cần thử tới đó.

```cpp
bool is_prime(long long n) {
    if (n < 2) return false;
    for (long long i = 2; i * i <= n; i++)
        if (n % i == 0) return false;
    return true;
}
```

Viết `i * i <= n` với `i` kiểu `long long`, đừng viết `i <= sqrt(n)`: phép căn vừa chậm vừa có thể sai một đơn vị khi $n$ lớn. Cách này chạy tốt tới khoảng $n = 10^{14}$ cho một số.

Số $1$ không phải số nguyên tố. Đây là test mà ai cũng quên ít nhất một lần.

## Sàng: mọi số nguyên tố đến $n$

```cpp
vector<bool> composite(n + 1);
vector<int> primes;
for (int i = 2; i <= n; i++) {
    if (composite[i]) continue;
    primes.push_back(i);
    for (long long j = 1LL * i * i; j <= n; j += i) composite[j] = true;
}
```

Bắt đầu gạch từ $i^2$ vì các bội nhỏ hơn đã bị số nguyên tố nhỏ hơn gạch rồi. Phải dùng `long long` cho $j$, vì $i \cdot i$ tràn `int` từ $i = 46341$. Độ phức tạp $O(n \log \log n)$, với $n = 10^7$ mất chưa đến một phần mười giây.

## Phân tích thừa số nguyên tố

```cpp
vector<pair<long long, int>> factorize(long long n) {
    vector<pair<long long, int>> result;
    for (long long p = 2; p * p <= n; p++) {
        int power = 0;
        while (n % p == 0) {
            n /= p;
            power++;
        }
        if (power) result.push_back({p, power});
    }
    if (n > 1) result.push_back({n, 1});  // phần còn lại là một số nguyên tố
    return result;
}
```

Dòng cuối rất hay bị quên. Với $n = 14$, vòng lặp chỉ tìm được số $2$, còn $7$ nằm ở phần còn lại.

Cần phân tích **nhiều số** nhỏ (đến $10^7$) thì sàng trước ước nguyên tố nhỏ nhất của mỗi số, sau đó mỗi số chỉ mất $O(\log n)$:

```cpp
vector<int> smallest(n + 1);
for (int i = 2; i <= n; i++)
    if (!smallest[i])
        for (int j = i; j <= n; j += i)
            if (!smallest[j]) smallest[j] = i;

// phân tích x
while (x > 1) {
    cout << smallest[x] << ' ';
    x /= smallest[x];
}
```

## Số ước và tổng ước

Nếu $n = p_1^{k_1} p_2^{k_2} \cdots$ thì:

- số ước là $(k_1 + 1)(k_2 + 1)\cdots$
- tổng các ước là $\dfrac{p_1^{k_1 + 1} - 1}{p_1 - 1} \cdot \dfrac{p_2^{k_2 + 1} - 1}{p_2 - 1} \cdots$

Ví dụ $12 = 2^2 \cdot 3$ có $3 \cdot 2 = 6$ ước, tổng là $7 \cdot 4 = 28$.

Liệt kê ước của một số thì duyệt $i$ đến $\sqrt n$, mỗi $i$ chia hết cho ta hai ước $i$ và $n / i$. Khi $i \cdot i = n$ thì chỉ tính một lần.

Vài con số đáng nhớ: số có nhiều ước nhất trong các số đến $10^6$ có $240$ ước, đến $10^9$ có $1344$ ước, đến $10^{18}$ có $103680$ ước. Có $78498$ số nguyên tố nhỏ hơn $10^6$.
