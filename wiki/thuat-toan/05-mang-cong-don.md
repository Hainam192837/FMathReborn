---
title: Mảng cộng dồn và mảng hiệu
topic: Dãy số
summary: Trả lời tổng một đoạn trong một phép trừ, và cộng vào cả đoạn chỉ bằng hai phép ghi.
keywords: prefix sum, tong doan, difference array, mang hieu, cong don 2 chieu
problems: fmtongdoan prob4lvc shurimaazr
---
## Cộng dồn một chiều

Gọi $p_i = a_1 + a_2 + \dots + a_i$ và $p_0 = 0$. Khi đó tổng đoạn từ $l$ đến $r$ là $p_r - p_{l-1}$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> p(n + 1);
    for (int i = 1; i <= n; i++) {
        cin >> p[i];
        p[i] += p[i - 1];
    }
    while (q--) {
        int l, r;
        cin >> l >> r;
        cout << p[r] - p[l - 1] << '\n';
    }
}
```

Đánh số từ $1$ và để trống ô $0$ thì không phải xét riêng trường hợp $l = 1$. Nhớ dùng `long long`: $10^5$ số, mỗi số $10^9$, tổng là $10^{14}$.

## Đếm, không chỉ cộng

Cộng dồn dùng được cho mọi thứ đếm được: số lượng số chẵn, số chữ `a`, số số nguyên tố tính đến vị trí $i$. Có vài loại cần đếm thì dùng vài mảng.

## Cộng dồn hai chiều

$p_{i,j}$ là tổng hình chữ nhật từ góc $(1, 1)$ đến $(i, j)$.

```cpp
for (int i = 1; i <= n; i++)
    for (int j = 1; j <= m; j++)
        p[i][j] = a[i][j] + p[i - 1][j] + p[i][j - 1] - p[i - 1][j - 1];

// tổng hình chữ nhật từ (x1, y1) đến (x2, y2)
long long sum = p[x2][y2] - p[x1 - 1][y2] - p[x2][y1 - 1] + p[x1 - 1][y1 - 1];
```

Phần góc bị trừ hai lần nên phải cộng lại một lần.

## Mảng hiệu: việc ngược lại

Có nhiều lệnh "cộng $x$ vào mọi ô từ $l$ đến $r$", và chỉ cần xem kết quả ở cuối. Đừng cộng từng ô, chỉ đánh dấu hai đầu:

```cpp
vector<long long> d(n + 2);
while (q--) {
    int l, r;
    long long x;
    cin >> l >> r >> x;
    d[l] += x;
    d[r + 1] -= x;
}
for (int i = 1; i <= n; i++) d[i] += d[i - 1];  // giờ d[i] là tổng đã cộng vào ô i
```

Tổng cộng $O(n + q)$. Nếu các lệnh cộng và các câu hỏi xen kẽ nhau thì cách này không dùng được nữa, hãy xem [cây Fenwick](/wiki/cay-fenwick/).

## Đếm đoạn con có tổng bằng $k$

Đoạn $(l, r]$ có tổng $k$ khi $p_l = p_r - k$. Vừa đi vừa nhớ mỗi giá trị cộng dồn đã gặp mấy lần:

```cpp
map<long long, int> seen;
seen[0] = 1;
long long sum = 0, answer = 0;
for (int x : a) {
    sum += x;
    auto it = seen.find(sum - k);
    if (it != seen.end()) answer += it->second;
    seen[sum]++;
}
```

Thay "tổng bằng $k$" thành "tổng chia hết cho $k$" thì lưu số dư của tổng thay cho tổng.
