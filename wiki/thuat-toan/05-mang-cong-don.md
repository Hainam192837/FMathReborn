---
title: Mảng cộng dồn và mảng hiệu
topic: Dãy số
summary: Trả lời tổng một đoạn trong một phép trừ, và cộng vào cả đoạn chỉ bằng hai phép ghi.
keywords: prefix sum, tong doan, difference array, mang hieu, cong don 2 chieu
problems: fmtongdoan prob4lvc shurimaazr
---
## Cộng dồn một chiều

Cho dãy $n$ số và $q$ câu hỏi, mỗi câu hỏi tổng các số từ vị trí `trai` đến vị trí `phai`. Cộng lại từ đầu cho mỗi câu hỏi thì quá chậm. Thay vào đó, tính sẵn `tong[i]` là tổng của $i$ số đầu tiên:

| $i$ | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `a[i]` | | 3 | 1 | 4 | 1 | 5 |
| `tong[i]` | 0 | 3 | 4 | 8 | 9 | 14 |

Tổng từ vị trí 2 đến vị trí 4 là tổng 4 số đầu bỏ đi tổng 1 số đầu: `tong[4] - tong[1]`, tức $9 - 3 = 6$. Đúng bằng $1 + 4 + 1$.

```text
Nhập:
5 2
3 1 4 1 5
2 4
1 5

In ra:
6
14
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1000005];
long long tong[1000005];      // tong[i] = a[1] + a[2] + ... + a[i]

int main() {
    int n, q;
    cin >> n >> q;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    // Bước 1: tính sẵn mảng cộng dồn
    tong[0] = 0;
    for (int i = 1; i <= n; i++) {
        tong[i] = tong[i - 1] + a[i];
    }

    // Bước 2: mỗi câu hỏi chỉ còn một phép trừ
    for (int lan = 1; lan <= q; lan++) {
        int trai, phai;
        cin >> trai >> phai;
        cout << tong[phai] - tong[trai - 1] << "\n";
    }
    return 0;
}
```

Đánh số từ $1$ và để ô $0$ bằng $0$ thì không phải xét riêng trường hợp `trai = 1`. Nhớ dùng `long long`: $10^5$ số, mỗi số $10^9$, tổng là $10^{14}$.

## Đếm cũng là cộng dồn

Cộng dồn dùng được cho mọi thứ đếm được: có bao nhiêu số chẵn, bao nhiêu chữ `a`, bao nhiêu số nguyên tố tính đến vị trí $i$. Ví dụ đếm số chẵn:

```cpp
// so_chan[i] = có bao nhiêu số chẵn trong i số đầu tiên
for (int i = 1; i <= n; i++) {
    so_chan[i] = so_chan[i - 1];
    if (a[i] % 2 == 0) {
        so_chan[i]++;
    }
}
// Số lượng số chẵn từ trai đến phai: so_chan[phai] - so_chan[trai - 1]
```

## Cộng dồn hai chiều

Cho bảng $n$ hàng, $m$ cột. Mỗi câu hỏi cho ô góc trên trái $(x_1, y_1)$ và ô góc dưới phải $(x_2, y_2)$, hỏi tổng các số trong hình chữ nhật đó. Lần này `tong[i][j]` là tổng của hình chữ nhật từ ô $(1, 1)$ đến ô $(i, j)$.

```text
Nhập:
3 3 2
1 2 3
4 5 6
7 8 9
2 2 3 3
1 1 2 2

In ra:
28
12
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1005][1005];
long long tong[1005][1005];

int main() {
    int n, m, q;
    cin >> n >> m >> q;
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            cin >> a[i][j];
        }
    }

    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            tong[i][j] = a[i][j]
                       + tong[i - 1][j]           // cộng phần phía trên
                       + tong[i][j - 1]           // cộng phần bên trái
                       - tong[i - 1][j - 1];      // góc này vừa bị cộng hai lần
        }
    }

    for (int lan = 1; lan <= q; lan++) {
        int x1, y1, x2, y2;
        cin >> x1 >> y1 >> x2 >> y2;
        long long ket_qua = tong[x2][y2]
                          - tong[x1 - 1][y2]         // bỏ phần phía trên
                          - tong[x2][y1 - 1]         // bỏ phần bên trái
                          + tong[x1 - 1][y1 - 1];    // góc này vừa bị bỏ hai lần
        cout << ket_qua << "\n";
    }
    return 0;
}
```

## Mảng hiệu: cộng vào cả đoạn

Bài toán ngược lại: ban đầu $n$ ô đều bằng $0$. Có $q$ lệnh "cộng $x$ vào mọi ô từ `trai` đến `phai`", cuối cùng in ra cả dãy. Đừng cộng từng ô. Chỉ ghi lại hai chỗ có thay đổi: từ ô `trai` trở đi thì thêm $x$, từ ô `phai + 1` trở đi thì thôi.

```text
Nhập:
5 2
1 3 10
2 5 1

In ra:
10 11 11 1 1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long hieu[1000005];      // hieu[i] = ô i hơn ô i - 1 bao nhiêu

int main() {
    int n, q;
    cin >> n >> q;
    for (int lan = 1; lan <= q; lan++) {
        int trai, phai;
        long long x;
        cin >> trai >> phai >> x;
        hieu[trai] += x;          // từ ô trai trở đi: thêm x
        hieu[phai + 1] -= x;      // từ ô phai + 1 trở đi: trả lại x
    }

    // Cộng dồn các thay đổi thì ra giá trị của từng ô
    long long gia_tri = 0;
    for (int i = 1; i <= n; i++) {
        gia_tri += hieu[i];
        cout << gia_tri << " ";
    }
    return 0;
}
```

Mỗi lệnh chỉ hai phép tính, tổng cộng $O(n + q)$. Nếu các lệnh cộng và các câu hỏi xen kẽ nhau thì cách này không dùng được nữa, hãy xem [cây Fenwick](/wiki/cay-fenwick/).

## Đếm đoạn con có tổng bằng k

Cho dãy $n$ số (có thể âm), đếm số đoạn liên tiếp có tổng đúng bằng $k$.

Gọi `tong` là tổng từ đầu dãy đến vị trí đang xét. Một đoạn kết thúc ở đây có tổng $k$ khi phần đứng trước nó có tổng bằng `tong - k`. Vậy vừa đi vừa nhớ xem mỗi tổng đã gặp mấy lần.

```text
Nhập:
5 5
1 4 5 0 5

In ra:
5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long k;
    cin >> n >> k;

    map<long long, int> da_gap;     // da_gap[t] = đã gặp tổng t mấy lần
    da_gap[0] = 1;                  // lúc chưa có số nào thì tổng là 0

    long long tong = 0;
    long long dap_an = 0;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        tong += x;
        dap_an += da_gap[tong - k]; // mỗi lần đã gặp cho một đoạn kết thúc ở i
        da_gap[tong]++;
    }
    cout << dap_an;
    return 0;
}
```

Năm đoạn đó là `1 4`, `5`, `5 0`, `0 5` và `5` ở cuối.

Đề hỏi "tổng chia hết cho $k$" thì nhớ số dư của tổng khi chia cho $k$, thay vì nhớ cả tổng.
