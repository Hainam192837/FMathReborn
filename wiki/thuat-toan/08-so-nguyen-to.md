---
title: Số nguyên tố và ước số
topic: Số học
summary: Kiểm tra nguyên tố, sàng Eratosthenes, phân tích thừa số và đếm ước.
keywords: sieve, sang nguyen to, eratosthenes, phan tich thua so, uoc so, tong uoc
problems: sophongphu vong1dtdtm probl3lvlb
---
## Kiểm tra một số

Nếu $n = a \cdot b$ thì một trong hai số không vượt quá $\sqrt n$. Vì vậy chỉ cần thử các ước đến $\sqrt n$, không thấy ước nào thì $n$ là số nguyên tố.

```text
Nhập:
97

In ra:
YES
```

```cpp
#include <bits/stdc++.h>
using namespace std;

bool la_nguyen_to(long long n) {
    if (n < 2) {
        return false;            // 0 và 1 không phải số nguyên tố
    }
    for (long long i = 2; i * i <= n; i++) {
        if (n % i == 0) {
            return false;        // i là ước của n
        }
    }
    return true;                 // thử hết mà không thấy ước nào
}

int main() {
    long long n;
    cin >> n;
    if (la_nguyen_to(n)) {
        cout << "YES";
    } else {
        cout << "NO";
    }
    return 0;
}
```

Viết `i * i <= n` với `i` kiểu `long long`, đừng viết `i <= sqrt(n)`: phép căn vừa chậm vừa có thể sai một đơn vị khi $n$ lớn. Cách này chạy tốt tới khoảng $n = 10^{14}$ cho một số.

## Sàng: mọi số nguyên tố đến n

Viết ra các số từ $2$ đến $n$. Số đầu tiên chưa bị gạch là số nguyên tố, gạch hết các bội của nó. Rồi xét số chưa bị gạch tiếp theo, và lặp lại.

```text
Nhập:
30

In ra:
2 3 5 7 11 13 17 19 23 29
```

```cpp
#include <bits/stdc++.h>
using namespace std;

bool bi_gach[10000005];          // ban đầu mọi ô là false: chưa số nào bị gạch

int main() {
    int n;
    cin >> n;
    for (int i = 2; i <= n; i++) {
        if (bi_gach[i] == false) {
            cout << i << " ";    // không ai gạch i, vậy i là số nguyên tố

            // Gạch các bội của i, bắt đầu từ i * i
            for (long long boi = (long long)i * i; boi <= n; boi += i) {
                bi_gach[boi] = true;
            }
        }
    }
    return 0;
}
```

Bắt đầu từ $i \cdot i$ vì các bội nhỏ hơn như $2i$, $3i$ đã bị số $2$, số $3$ gạch rồi. Phải tính $i \cdot i$ bằng `long long`, vì nó tràn `int` từ $i = 46341$. Độ phức tạp $O(n \log \log n)$, với $n = 10^7$ phần sàng mất chưa đến một phần mười giây.

## Phân tích thừa số nguyên tố

Chia $n$ cho $2$ tới khi không chia được nữa, rồi cho $3$, và cứ thế. In mỗi thừa số cùng số mũ của nó.

```text
Nhập:
360

In ra:
2 3
3 2
5 1
```

Nghĩa là $360 = 2^3 \cdot 3^2 \cdot 5^1$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;
    for (long long p = 2; p * p <= n; p++) {
        int so_mu = 0;
        while (n % p == 0) {         // còn chia hết cho p thì chia tiếp
            n = n / p;
            so_mu++;
        }
        if (so_mu > 0) {
            cout << p << " " << so_mu << "\n";
        }
    }
    if (n > 1) {                     // phần còn lại là một số nguyên tố
        cout << n << " " << 1 << "\n";
    }
    return 0;
}
```

Khối `if` cuối cùng rất hay bị quên. Với $n = 14$, vòng lặp chỉ tìm được số $2$, còn $7$ nằm ở phần còn lại.

Vì sao `p` luôn là số nguyên tố? Vì mọi thừa số nhỏ hơn `p` đã bị chia hết ra khỏi $n$ rồi.

## Phân tích nhiều số

Cần phân tích hàng trăm nghìn số thì chuẩn bị trước: với mỗi số, ghi lại **ước nguyên tố nhỏ nhất** của nó. Sau đó cứ chia dần cho ước ấy.

```text
Nhập:
3
12 97 360

In ra:
2 2 3
97
2 2 2 3 3 5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const int MAX = 1000000;            // các số cần phân tích không quá 10^6
int uoc_nho_nhat[MAX + 5];          // ước nguyên tố nhỏ nhất, 0 là chưa biết

int main() {
    // Chuẩn bị: giống sàng, nhưng ghi lại số nào đã gạch
    for (int i = 2; i <= MAX; i++) {
        if (uoc_nho_nhat[i] == 0) {                  // i là số nguyên tố
            for (int boi = i; boi <= MAX; boi += i) {
                if (uoc_nho_nhat[boi] == 0) {
                    uoc_nho_nhat[boi] = i;
                }
            }
        }
    }

    int q;
    cin >> q;
    for (int lan = 1; lan <= q; lan++) {
        int x;
        cin >> x;
        while (x > 1) {
            int p = uoc_nho_nhat[x];
            cout << p << " ";
            x = x / p;
        }
        cout << "\n";
    }
    return 0;
}
```

Mỗi lần chia thì `x` giảm ít nhất một nửa, nên mỗi số chỉ mất $O(\log x)$.

## Các ước của một số

Ước luôn đi thành cặp: $i$ là ước thì $n / i$ cũng là ước. Duyệt $i$ đến $\sqrt n$ là gặp đủ mọi cặp. Chương trình này in số ước và tổng các ước:

```text
Nhập:
36

In ra:
9 91
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n;
    cin >> n;

    int so_uoc = 0;
    long long tong_uoc = 0;
    for (long long i = 1; i * i <= n; i++) {
        if (n % i == 0) {
            so_uoc++;                 // i là một ước
            tong_uoc += i;

            long long ban = n / i;    // ước còn lại của cặp
            if (ban != i) {           // khi i * i = n thì chỉ tính một lần
                so_uoc++;
                tong_uoc += ban;
            }
        }
    }
    cout << so_uoc << " " << tong_uoc;
    return 0;
}
```

Nếu đã phân tích được $n = p_1^{k_1} p_2^{k_2} \cdots$ thì có công thức:

- số ước là $(k_1 + 1)(k_2 + 1)\cdots$
- tổng các ước là $\dfrac{p_1^{k_1 + 1} - 1}{p_1 - 1} \cdot \dfrac{p_2^{k_2 + 1} - 1}{p_2 - 1} \cdots$

Ví dụ $12 = 2^2 \cdot 3$ có $3 \cdot 2 = 6$ ước, tổng là $7 \cdot 4 = 28$. Thêm công thức khác ở trang [công thức về ước và bội](/wiki/uoc-va-boi/).

Vài con số đáng nhớ: số có nhiều ước nhất trong các số đến $10^6$ có $240$ ước, đến $10^9$ có $1344$ ước, đến $10^{18}$ có $103680$ ước. Có $78498$ số nguyên tố nhỏ hơn $10^6$.
