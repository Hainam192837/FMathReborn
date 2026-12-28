---
title: Công thức trên bảng ô vuông
topic: Bảng và thời gian
summary: Đổi qua lại giữa số thứ tự và hàng cột, đường chéo, màu ô cờ, xoay bảng, số ở một ô của bảng xoắn ốc.
keywords: ma tran, bang so, duong cheo, ban co, xoan oc, xoay bang, lat bang, hang cot, quan hau, quan ma, grid, matrix, spiral, rotate
problems: hsg9ct21d fmxoayanh hsg12nt12b hsg9qt21b fmxoanoc fmquanhau
---
Trong trang này bảng có $n$ hàng, $m$ cột, đếm từ $1$. Ô $(i, j)$ nằm ở hàng $i$ (từ trên xuống), cột $j$ (từ trái sang).

## Số thứ tự và hàng cột

Đánh số các ô lần lượt từng hàng, trái sang phải:

| | Hàng, cột, số thứ tự đếm từ 1 | Tất cả đếm từ 0 |
|---|---|---|
| Số thứ tự của ô `(i, j)` | `(i - 1) * m + j` | `i * m + j` |
| Hàng của ô số `s` | `(s - 1) / m + 1` | `s / m` |
| Cột của ô số `s` | `(s - 1) % m + 1` | `s % m` |

Chỗ hay sai là quên trừ $1$ trước khi chia. Với $m = 5$, ô số $10$ nằm ở hàng $2$, cột $5$, mà `10 / 5 + 1` lại ra $3$.

Đi theo hình con rắn (hàng lẻ từ trái sang, hàng chẵn từ phải sang) thì ở hàng chẵn thay `j` bằng `m + 1 - j`.

## Đường chéo và ô cờ

| Cần | Công thức |
|---|---|
| Các ô trên cùng đường chéo đi xuống bên phải | có cùng `i - j` |
| Các ô trên cùng đường chéo đi xuống bên trái | có cùng `i + j` |
| Số đường chéo theo mỗi hướng | `n + m - 1` |
| Đường chéo chính, đường chéo phụ của bảng $n \times n$ | `i == j`, `i + j == n + 1` |
| Màu của ô trên bàn cờ | `(i + j) % 2` |
| Số ô cùng màu với ô $(1, 1)$ | `(n * m + 1) / 2` |
| Số bảng con hình chữ nhật có chứa ô $(i, j)$ | `i * j * (n - i + 1) * (m - j + 1)` |

Dùng `i - j` làm chỉ số mảng thì cộng thêm `m` để không bị âm: `cheo[i - j + m]`.

Hai quân cờ cách nhau `a` hàng và `b` cột (đều lấy giá trị tuyệt đối, không cùng một ô):

| Quân | Ăn được nhau khi (không có quân nào chắn) |
|---|---|
| Xe | `a == 0` hoặc `b == 0` |
| Tượng | `a == b` |
| Hậu | `a == 0` hoặc `b == 0` hoặc `a == b` |
| Mã | `a * b == 2` |
| Vua | `max(a, b) == 1` |

## Xoay và lật bảng

Ô $(i, j)$ của bảng $n$ hàng, $m$ cột chuyển tới ô nào:

| Phép biến đổi | Ô mới | Bảng mới |
|---|---|---|
| Xoay 90° cùng chiều kim đồng hồ | `(j, n + 1 - i)` | $m$ hàng, $n$ cột |
| Xoay 90° ngược chiều kim đồng hồ | `(m + 1 - j, i)` | $m$ hàng, $n$ cột |
| Xoay 180° | `(n + 1 - i, m + 1 - j)` | $n$ hàng, $m$ cột |
| Lật trái thành phải | `(i, m + 1 - j)` | $n$ hàng, $m$ cột |
| Lật trên thành dưới | `(n + 1 - i, j)` | $n$ hàng, $m$ cột |
| Đổi hàng thành cột | `(j, i)` | $m$ hàng, $n$ cột |

```text
Nhập:
2 3
1 2 3
4 5 6

In ra:
4 1
5 2
6 3
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[1005][1005];
int b[1005][1005];

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            cin >> a[i][j];
            b[j][n + 1 - i] = a[i][j];       // xoay cùng chiều kim đồng hồ
        }
    }

    for (int i = 1; i <= m; i++) {           // bảng mới có m hàng, n cột
        for (int j = 1; j <= n; j++) {
            cout << b[i][j] << " ";
        }
        cout << "\n";
    }
    return 0;
}
```

Không nhớ công thức thì thử một góc: xoay cùng chiều kim đồng hồ, ô $(1, 1)$ phải tới góc trên bên phải, tức là hàng $1$, cột $n$. Thay vào `(j, n + 1 - i)` được đúng $(1, n)$.

## Vòng và bảng xoắn ốc

Bóc bảng từ ngoài vào trong, lớp ngoài cùng là vòng $1$. Ô $(i, j)$ thuộc vòng

`min(min(i, j), min(n + 1 - i, m + 1 - j))`

tức là đếm từ mép gần nhất đi vào thì ô đó đứng thứ mấy. Bảng có `(min(n, m) + 1) / 2` vòng.

Điền $1, 2, 3, \dots$ theo hình xoắn ốc: từ góc trên bên trái đi sang phải, xuống dưới, sang trái, lên trên, rồi vào vòng trong. Bảng $4 \times 5$ trông như sau:

```text
 1   2   3   4   5
14  15  16  17   6
13  20  19  18   7
12  11  10   9   8
```

Bảng có tới $10^9$ hàng và $10^9$ cột thì không điền được, nhưng vẫn tính được ngay số ở ô $(i, j)$:

1. Tìm vòng $v$ chứa ô đó.
2. Bỏ $v - 1$ vòng ngoài thì còn một bảng nhỏ. Số ô đã bỏ là $n \cdot m$ trừ số ô của bảng nhỏ.
3. Đi theo cạnh của bảng nhỏ cho tới ô cần tìm.

```text
Nhập:
4 5
3 2

In ra:
20
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n, m, i, j;
    cin >> n >> m >> i >> j;

    // Bước 1: ô (i, j) thuộc vòng nào
    long long vong = min(min(i, j), min(n + 1 - i, m + 1 - j));

    // Bước 2: bỏ các vòng ngoài, còn bảng nhỏ có hang x cot ô
    long long hang = n - 2 * (vong - 1);
    long long cot = m - 2 * (vong - 1);
    long long da_bo = n * m - hang * cot;
    i = i - (vong - 1);                      // vị trí của ô trong bảng nhỏ
    j = j - (vong - 1);

    // Bước 3: đi theo cạnh của bảng nhỏ
    long long buoc;
    if (i == 1) {
        buoc = j;                                            // hàng trên
    } else if (j == cot) {
        buoc = cot + (i - 1);                                // cột phải
    } else if (i == hang) {
        buoc = cot + (hang - 1) + (cot - j);                 // hàng dưới
    } else {
        buoc = cot + (hang - 1) + (cot - 1) + (hang - i);    // cột trái
    }
    cout << da_bo + buoc;
    return 0;
}
```

Cần in cả bảng thì không phải tính từng ô như vậy. Giữ bốn biên trên, dưới, trái, phải của phần chưa điền rồi thu dần vào sẽ dễ viết hơn.
