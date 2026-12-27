---
title: Mẫu code mở đầu
topic: Đi thi
summary: Một khung ngắn để bắt đầu mỗi bài, và những thứ không nên cho vào mẫu.
keywords: template, mau, khung, bits/stdc++.h, macro, define
---
## C++

```cpp
#include <bits/stdc++.h>              // gọi mọi thư viện chuẩn
using namespace std;

long long a[1000005];                 // mảng lớn thì khai báo ngoài main

int main() {
    ios::sync_with_stdio(false);      // hai dòng này giúp đọc ghi nhanh hơn
    cin.tie(nullptr);

    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    // viết lời giải ở đây

    return 0;
}
```

Mảng khai báo ngoài `main` thì mọi ô bằng $0$ sẵn. Khai báo trong `main` thì ô nào chưa gán có giá trị lung tung, và mảng lớn sẽ làm chương trình chết.

## Một file có nhiều bộ test

Tách phần giải ra một hàm, mỗi bộ test gọi một lần. Ví dụ mỗi bộ test cho $n$ số, in ra tổng:

```text
Nhập:
2
3
1 2 3
2
10 20

In ra:
6
30
```

```cpp
#include <bits/stdc++.h>
using namespace std;

void giai_mot_bo() {
    int n;
    cin >> n;
    long long tong = 0;               // ở trong hàm nên bộ nào cũng bắt đầu từ 0
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        tong += x;
    }
    cout << tong << "\n";
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int so_bo;
    cin >> so_bo;
    for (int bo = 1; bo <= so_bo; bo++) {
        giai_mot_bo();
    }
    return 0;
}
```

Dùng mảng khai báo ở ngoài thì phải tự xoá trước mỗi bộ, và chỉ xoá phần đã dùng (từ $1$ đến $n$). Xoá cả $10^6$ ô ở mỗi bộ thì sẽ TLE.

## Python

```text
Nhập:
3
1 2 3

In ra:
6
```

```python
import sys


def main():
    du_lieu = sys.stdin.buffer.read().split()    # đọc hết, tách theo dấu cách
    n = int(du_lieu[0])
    a = list(map(int, du_lieu[1:n + 1]))
    print(sum(a))


main()
```

Đặt code trong hàm `main` nhanh hơn để ngoài, vì Python tìm biến trong hàm nhanh hơn biến toàn cục.

## Vài khai báo đáng có

```cpp
const long long MOD = 1000000007;                    // 10^9 + 7

const int VO_CUNG = 1000000000;                      // cho kiểu int
const long long VO_CUNG_LON = 4000000000000000000;   // cho kiểu long long

// Bốn hướng trên bảng: lên, xuống, trái, phải
int doi_hang[4] = {-1, 1, 0, 0};
int doi_cot[4] = {0, 0, -1, 1};
```

Số "vô cùng" phải lớn hơn mọi đáp số có thể, nhưng cộng hai lần thì không được tràn. Hai số ở trên đều thoả mãn điều thứ hai.

## Không nên cho vào mẫu

- **Hàng chục dòng `#define`.** `rep`, `pb`, `fi`, `se` gõ nhanh hơn vài giây, nhưng tìm lỗi mất thêm vài phút.
- **`#define int long long`.** Đọc bài về [tràn số](/wiki/tran-so/) để biết chỗ nào thật sự cần.
- **Thuật toán bạn chưa hiểu.** Mẫu segment tree chép về không giúp gì khi đề đòi sửa đúng chỗ bạn không hiểu.
- **`#pragma GCC optimize`.** Chỉ giảm thời gian chút ít, có khi còn làm chậm hơn. Sai độ phức tạp thì nó không cứu được.

## Đặt tên biến

Code trong wiki này đặt tên tiếng Việt không dấu, nói rõ biến chứa gì: `tong`, `dap_an`, `khoang_cach`. Bạn không phải gõ dài như vậy khi thi, nhưng đừng để cả chương trình chỉ toàn `a`, `b`, `c`, `x1`, `x2`. Nửa tiếng sau đọc lại, chính bạn cũng không nhớ chúng là gì.

## bits/stdc++.h

Nó gọi mọi thư viện chuẩn, chỉ có trong g++. Máy chấm FMath và Themis đều dùng được. Visual Studio thì không có, khi đó phải ghi từng thư viện: `<iostream>`, `<vector>`, `<algorithm>`, `<string>`, `<map>`, `<set>`, `<queue>`, `<cmath>`.
