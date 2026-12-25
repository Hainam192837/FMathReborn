---
title: Tìm kiếm nhị phân
topic: Dãy số
summary: Chia đôi vùng tìm kiếm, cả trên dãy đã sắp xếp lẫn trên chính đáp số.
keywords: binary search, chat nhi phan, lower_bound, upper_bound, nhi phan ket qua
problems: demsotslda prob3lvlc
---
Nhị phân dùng được khi câu trả lời có dạng "sai, sai, sai, đúng, đúng, đúng": có một ranh giới, bên trái toàn sai, bên phải toàn đúng. Việc của bạn là tìm ranh giới đó.

## Trên dãy đã sắp xếp

C++ có sẵn hai hàm, hãy nhớ kỹ sự khác nhau:

- `lower_bound(x)`: vị trí đầu tiên có giá trị **lớn hơn hoặc bằng** $x$.
- `upper_bound(x)`: vị trí đầu tiên có giá trị **lớn hơn** $x$.

```cpp
sort(a.begin(), a.end());
int smaller = lower_bound(a.begin(), a.end(), x) - a.begin();   // có bao nhiêu số nhỏ hơn x
int equal = upper_bound(a.begin(), a.end(), x) - a.begin() - smaller;  // có bao nhiêu số bằng x
bool found = equal > 0;
```

Với `set` và `map`, phải gọi `s.lower_bound(x)`. Viết `lower_bound(s.begin(), s.end(), x)` vẫn chạy đúng nhưng mất $O(n)$ mỗi lần, và bạn sẽ bị TLE.

## Trên đáp số

Nhiều bài hỏi "giá trị nhỏ nhất để làm được việc gì đó". Nếu làm được với $x$ thì cũng làm được với mọi giá trị lớn hơn $x$, bạn có thể đoán đáp số rồi kiểm tra.

Ví dụ: cắt $n$ thanh gỗ dài $a_i$ thành ít nhất $k$ đoạn bằng nhau, độ dài nguyên. Hỏi đoạn dài nhất có thể?

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long k;
    cin >> n >> k;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;

    auto enough = [&](long long len) {
        long long pieces = 0;
        for (long long x : a) pieces += x / len;
        return pieces >= k;
    };

    long long low = 0, high = *max_element(a.begin(), a.end());
    // luôn đúng: độ dài low làm được (0 coi như làm được), độ dài lớn hơn high thì không
    while (low < high) {
        long long mid = low + (high - low + 1) / 2;
        if (enough(mid)) low = mid;
        else high = mid - 1;
    }
    cout << low;
}
```

Mỗi lần kiểm tra mất $O(n)$, tổng cộng $O(n \log A)$ với $A$ là giá trị lớn nhất.

## Hai khuôn không bao giờ lặp vô hạn

| Cần tìm | `mid` | Khi đúng | Khi sai |
|---|---|---|---|
| Giá trị **nhỏ nhất** làm được | `(low + high) / 2` | `high = mid` | `low = mid + 1` |
| Giá trị **lớn nhất** làm được | `(low + high + 1) / 2` | `low = mid` | `high = mid - 1` |

Quy tắc nhớ: nhánh nào gán `low = mid` thì `mid` phải làm tròn lên. Nếu không, khi còn hai giá trị, `mid` sẽ bằng `low` mãi mãi.

## Trên số thực

Đừng dừng theo điều kiện `high - low > 1e-9`, nó có thể không bao giờ dừng. Lặp cố định 100 lần là đủ cho mọi bài:

```cpp
double low = 0, high = 1e9;
for (int step = 0; step < 100; step++) {
    double mid = (low + high) / 2;
    if (ok(mid)) high = mid;
    else low = mid;
}
```
