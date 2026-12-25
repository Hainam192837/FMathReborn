---
title: Mẫu code mở đầu
topic: Đi thi
summary: Một khung ngắn để bắt đầu mỗi bài, và những thứ không nên cho vào mẫu.
keywords: template, mau, khung, bits/stdc++.h, macro, define
---
## C++

```cpp
#include <bits/stdc++.h>
using namespace std;

typedef long long ll;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<ll> a(n);
    for (auto &x : a) cin >> x;

    return 0;
}
```

Có nhiều bộ test trong một file thì tách phần giải ra một hàm. Mọi biến nằm trong hàm nên không sợ quên xoá dữ liệu của bộ trước:

```cpp
void solve() {
    int n;
    cin >> n;
    // ...
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    cin >> t;
    while (t--) solve();
}
```

Có $t$ bộ test thì đừng xoá cả mảng $10^6$ ô ở mỗi bộ. Chỉ xoá phần đã dùng, nếu không sẽ TLE.

## Python

```python
import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    a = list(map(int, data[1:n + 1]))
    print(sum(a))


main()
```

Đặt code trong hàm `main` nhanh hơn để ngoài, vì Python tìm biến trong hàm nhanh hơn biến toàn cục. Đọc hết một lần bằng `sys.stdin.buffer.read()` là cách nhanh nhất.

## Vài khai báo đáng có

```cpp
const int INF = 1e9 + 7;
const ll LINF = 4e18;
const int MOD = 1e9 + 7;
const int dx[] = {-1, 0, 1, 0}, dy[] = {0, 1, 0, -1};  // lên, phải, xuống, trái
```

`INF` phải lớn hơn mọi đáp số có thể, nhưng cộng hai `INF` không được tràn. Cộng hai `LINF` ở trên vẫn nằm trong `long long`.

## Không nên cho vào mẫu

- **Hàng chục dòng `#define`.** `rep`, `pb`, `fi`, `se` gõ nhanh hơn vài giây, nhưng tìm lỗi mất thêm vài phút.
- **`#define int long long`.** Đọc bài về [tràn số](/wiki/tran-so/) để biết chỗ nào thật sự cần.
- **Thuật toán bạn chưa hiểu.** Mẫu segment tree chép về không giúp gì khi đề đòi sửa đúng chỗ bạn không hiểu.
- **`#pragma GCC optimize`.** Chỉ giảm thời gian chút ít, có khi còn làm chậm hơn. Sai độ phức tạp thì nó không cứu được.

## bits/stdc++.h

Nó gọi mọi thư viện chuẩn, chỉ có trong g++. Máy chấm FMath và Themis đều dùng được. Visual Studio thì không có, khi đó phải ghi từng thư viện: `<iostream>`, `<vector>`, `<algorithm>`, `<string>`, `<map>`, `<set>`, `<queue>`, `<cmath>`.
