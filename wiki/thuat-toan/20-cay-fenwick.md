---
title: Cây Fenwick (BIT)
topic: Cấu trúc dữ liệu
summary: Vừa sửa từng phần tử vừa hỏi tổng một đoạn, mỗi việc O(log n), chỉ với vài dòng code.
keywords: fenwick, bit, binary indexed tree, nghich the, inversion, cap nhat
---
[Mảng cộng dồn](/wiki/mang-cong-don/) trả lời tổng một đoạn trong $O(1)$, nhưng sửa một phần tử thì phải tính lại $O(n)$. Cây Fenwick làm cả hai việc trong $O(\log n)$.

```cpp
struct Fenwick {
    int n;
    vector<long long> t;

    Fenwick(int n) : n(n), t(n + 1) {}

    void add(int i, long long x) {       // a[i] += x
        for (; i <= n; i += i & -i) t[i] += x;
    }

    long long sum(int i) {               // a[1] + ... + a[i]
        long long s = 0;
        for (; i > 0; i -= i & -i) s += t[i];
        return s;
    }

    long long sum(int l, int r) { return sum(r) - sum(l - 1); }
};
```

`i & -i` là bit $1$ thấp nhất của $i$. Ô `t[i]` giữ tổng của đúng ngần ấy phần tử, kết thúc ở $i$. Ví dụ $12 = 1100_2$ nên `t[12]` giữ tổng $a_9 + a_{10} + a_{11} + a_{12}$.

**Phải đánh số từ 1.** Gọi `add(0, x)` là lặp vô hạn, vì $0$ cộng $0$ mãi vẫn là $0$.

Muốn **gán** `a[i] = x` thì cộng phần chênh lệch: `add(i, x - a[i])`, rồi nhớ cập nhật `a[i]`.

## Đếm nghịch thế

Nghịch thế là cặp $i < j$ mà $a_i > a_j$. Đi từ trái sang phải, hỏi trong các số đã gặp có bao nhiêu số lớn hơn $a_j$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> a(n);
    for (auto &x : a) cin >> x;

    // nén: thay mỗi số bằng thứ hạng của nó, từ 1
    vector<int> s = a;
    sort(s.begin(), s.end());
    s.erase(unique(s.begin(), s.end()), s.end());
    for (auto &x : a) x = lower_bound(s.begin(), s.end(), x) - s.begin() + 1;

    int m = s.size();
    vector<int> t(m + 1);
    long long answer = 0;
    for (int j = 0; j < n; j++) {
        int not_greater = 0;
        for (int i = a[j]; i > 0; i -= i & -i) not_greater += t[i];
        answer += j - not_greater;
        for (int i = a[j]; i <= m; i += i & -i) t[i]++;
    }
    cout << answer;
}
```

Bước **nén** rất hay dùng: khi chỉ thứ tự lớn bé quan trọng, các số đến $10^9$ thu về còn $1..n$.

## Cộng cả đoạn, hỏi một phần tử

Dùng cây trên mảng hiệu: cộng $x$ vào đoạn $[l, r]$ là `add(l, x)` và `add(r + 1, -x)`. Giá trị của phần tử $i$ là `sum(i)`.

## Khi nào không dùng được

Fenwick cần phép tính có thể trừ ngược lại, như tổng hoặc xor. Với nhỏ nhất, lớn nhất trên đoạn bất kỳ, hãy dùng [segment tree](/wiki/segment-tree/).
