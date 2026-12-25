---
title: Bài toán cái túi và đổi tiền
topic: Quy hoạch động
summary: Chọn đồ sao cho giá trị lớn nhất mà không quá sức chứa, và vì sao chiều của vòng lặp lại quan trọng.
keywords: knapsack, ba lo, cai tui, doi tien, coin change, tong tap con, subset sum
problems: chiecbalo5
---
Có $n$ món đồ, món thứ $i$ nặng $w_i$ và có giá trị $v_i$. Túi chịu được $S$. Chọn đồ để tổng giá trị lớn nhất.

Gọi $d_j$ là giá trị lớn nhất khi tổng khối lượng không quá $j$. Xét từng món, món đang xét hoặc được lấy hoặc không:

$$d_j = \max(d_j,\ d_{j - w_i} + v_i)$$

## Mỗi món một lần: duyệt $j$ giảm dần

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, S;
    cin >> n >> S;
    vector<long long> d(S + 1);
    for (int i = 0; i < n; i++) {
        int w;
        long long v;
        cin >> w >> v;
        for (int j = S; j >= w; j--) d[j] = max(d[j], d[j - w] + v);
    }
    cout << d[S];
}
```

## Mỗi món lấy bao nhiêu cũng được: duyệt $j$ tăng dần

```cpp
for (int j = w; j <= S; j++) d[j] = max(d[j], d[j - w] + v);
```

Hai đoạn chỉ khác chiều của vòng lặp. Khi đi giảm dần, $d_{j-w}$ vẫn là giá trị **trước khi** xét món này, nên món chỉ được dùng một lần. Khi đi tăng dần, $d_{j-w}$ có thể đã chứa món này rồi, nên món được dùng lại.

## Ba biến thể của đổi tiền

Có các loại tờ tiền, mỗi loại dùng thoải mái.

**Ít tờ nhất** để được đúng $S$: thay "lớn nhất" bằng "nhỏ nhất" và cơ sở $d_0 = 0$, các ô khác là vô cùng.

```cpp
const int INF = 1e9;
vector<int> d(S + 1, INF);
d[0] = 0;
for (int w : coins)
    for (int j = w; j <= S; j++) d[j] = min(d[j], d[j - w] + 1);
// d[S] == INF nghĩa là không đổi được
```

**Đếm số cách**, không kể thứ tự ($1 + 2$ và $2 + 1$ là một cách): loại tiền ở vòng ngoài.

```cpp
ways[0] = 1;
for (int w : coins)
    for (int j = w; j <= S; j++) ways[j] = (ways[j] + ways[j - w]) % MOD;
```

**Đếm số cách**, có kể thứ tự: đổi chỗ hai vòng lặp, tổng $j$ ở vòng ngoài. Đây chính là bài leo cầu thang.

## Có tạo được tổng $S$ không

Chỉ cần đúng hay sai thì dùng `bitset`, nhanh hơn 64 lần:

```cpp
bitset<100001> can;
can[0] = 1;
for (int w : a) can |= can << w;
// can[S] cho biết có tạo được tổng S không
```

## Khi $S$ quá lớn

Bảng có $S$ ô nên $S = 10^9$ là không thể. Xem lại giới hạn khác:

- Tổng giá trị nhỏ: đổi vai, $d_v$ là khối lượng nhỏ nhất để đạt giá trị $v$.
- $n \le 40$: chia đồ làm hai nửa, liệt kê $2^{20}$ tập con mỗi nửa rồi ghép bằng [tìm kiếm nhị phân](/wiki/tim-kiem-nhi-phan/).
