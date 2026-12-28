---
title: Công thức đếm
topic: Đếm
summary: Chọn đúng công thức trong bốn kiểu chọn, đếm hình trên lưới, đếm cặp theo nhóm và đếm phần ngược lại.
keywords: to hop, chinh hop, chinh hop lap, hoan vi, dem hinh chu nhat, dem hinh vuong, duong cheo da giac, dem cap, phan bu, count
problems: hsg9vt21b hsg9bd20b hsg9dn22d hsg12qng24b hsg9hcm22c hsg9vp21c hsg11bg20d
---
## Hai câu hỏi trước khi đếm

Chọn $k$ thứ trong $n$ thứ khác nhau. Hãy hỏi: đổi thứ tự có thành cách mới không? Một thứ có được chọn nhiều lần không?

| | Được chọn lại | Mỗi thứ chỉ một lần |
|---|---|---|
| **Có kể thứ tự** | $n^k$ | $n(n-1)(n-2)\cdots(n-k+1)$ |
| **Không kể thứ tự** | $C(n+k-1,\ k)$ | $C(n,\ k)$ |

Lấy $n = 4$ chữ cái A, B, C, D và $k = 2$ thì bốn ô cho $16$, $12$, $10$, $6$ cách. Ví dụ cho từng ô:

- $n^k$: mật khẩu dài $k$, mỗi ký tự là một trong $n$ loại.
- $n(n-1)\cdots$: trao huy chương vàng, bạc, đồng cho ba trong $n$ bạn.
- $C(n,\ k)$: chọn $k$ bạn đi trực nhật.
- $C(n+k-1,\ k)$: mua $k$ cây kem, tiệm có $n$ vị.

Khi ghép nhiều việc: làm việc này **rồi** làm việc kia thì **nhân**, làm việc này **hoặc** việc kia thì **cộng**.

Cách tính $C(n,\ k)$ với số nhỏ, số lớn và khi phải lấy dư nằm ở trang [tổ hợp](/wiki/to-hop/).

## Những phép đếm hay gặp

| Đếm | Công thức | Ví dụ |
|---|---|---|
| Hình chữ nhật trong lưới $m \times n$ ô | $\dfrac{m(m+1)}{2} \cdot \dfrac{n(n+1)}{2}$ | $2 \times 3$: 18 |
| Hình vuông mọi cỡ trong lưới $n \times n$ ô | $\dfrac{n(n+1)(2n+1)}{6}$ | $3 \times 3$: 14 |
| Đường đi từ góc trên trái tới góc dưới phải của bảng $m \times n$ ô, chỉ sang phải hoặc xuống | $C(m+n-2,\ m-1)$ | $3 \times 3$: 6 |
| Đường chéo của đa giác lồi $n$ cạnh | $\dfrac{n(n-3)}{2}$ | $n = 5$: 5 |
| Số trận khi $n$ đội đá vòng tròn một lượt | $\dfrac{n(n-1)}{2}$ | $n = 4$: 6 |
| Số trận khi $n$ đội đá loại trực tiếp | $n - 1$ | $n = 16$: 15 |
| Xếp $n$ người quanh bàn tròn, xoay bàn không tính là cách mới | $(n-1)!$ | $n = 4$: 6 |
| Số có đúng $k$ chữ số | $9 \cdot 10^{k-1}$ | $k = 3$: 900 |
| Số đối xứng có đúng $k$ chữ số | $9 \cdot 10^{h-1}$, với $h$ là $k/2$ làm tròn lên | $k = 3$: 90 |

Hình chữ nhật trong lưới được xác định bởi hai đường ngang và hai đường dọc. Lưới $m \times n$ ô có $m + 1$ đường ngang và $n + 1$ đường dọc, nên đáp số là $C(m+1,\ 2) \cdot C(n+1,\ 2)$. Công thức trong bảng chính là số này.

## Đếm cặp theo nhóm

Bài đếm cặp với $n$ lớn thường không cần xét từng cặp. Chia các số thành nhóm, đếm mỗi nhóm có bao nhiêu số, rồi dùng hai công thức:

- Hai phần tử trong **cùng một nhóm** có $c$ phần tử: $\dfrac{c(c-1)}{2}$ cặp.
- Mỗi phần tử ở **một nhóm khác nhau**, hai nhóm có $c$ và $d$ phần tử: $c \cdot d$ cặp.

Ví dụ: có bao nhiêu cặp có tổng chia hết cho $k$? Chỉ số dư khi chia cho $k$ là quan trọng, nên mỗi số dư là một nhóm. Số dư $r$ phải ghép với số dư $k - r$. Số dư $0$ ghép với chính nó, và khi $k$ chẵn thì số dư $k/2$ cũng vậy.

```text
Nhập:
6 3
1 2 3 4 5 6

In ra:
5
```

Năm cặp đó là $(1, 2)$, $(1, 5)$, $(2, 4)$, $(3, 6)$, $(4, 5)$.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long dem[1000005];              // dem[r] = có bao nhiêu số chia k dư r

int main() {
    int n, k;
    cin >> n >> k;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        dem[x % k]++;
    }

    long long dap_an = dem[0] * (dem[0] - 1) / 2;        // dư 0 ghép với dư 0
    for (int r = 1; r < k - r; r++) {
        dap_an += dem[r] * dem[k - r];                   // dư r ghép với dư k - r
    }
    if (k % 2 == 0) {
        dap_an += dem[k / 2] * (dem[k / 2] - 1) / 2;     // dư k/2 ghép với dư k/2
    }
    cout << dap_an;
    return 0;
}
```

Chương trình này dùng cho các số không âm. Có số âm thì thay `x % k` bằng `(x % k + k) % k`.

Đếm cặp bằng nhau thì mỗi giá trị là một nhóm. Đếm cặp có tích chẵn thì chia thành hai nhóm chẵn và lẻ.

## Đếm phần ngược lại

Đề hỏi "có **ít nhất một**" thì thường nên lấy tất cả trừ đi "**không có** cái nào":

| Cần đếm | Tất cả | Trừ đi |
|---|---|---|
| Số có $k$ chữ số chứa ít nhất một chữ số 5 | $9 \cdot 10^{k-1}$ | $8 \cdot 9^{k-1}$ (không có chữ số 5) |
| Cặp có tích chẵn trong $n$ số, có $c$ số lẻ | $\dfrac{n(n-1)}{2}$ | $\dfrac{c(c-1)}{2}$ (cả hai số đều lẻ) |
| Tập con có tích chia hết cho 2 | $2^n$ | $2^c$ (chỉ gồm số lẻ, kể cả tập rỗng) |
| Nhóm $k$ bạn có ít nhất một bạn nữ, lớp có $n$ bạn, trong đó $m$ bạn nam | $C(n,\ k)$ | $C(m,\ k)$ (toàn bạn nam) |

Có nhiều điều kiện chồng lên nhau thì dùng [bù trừ](/wiki/to-hop/).

## Hoán vị thứ k

Viết mọi hoán vị của $1, 2, \dots, n$ theo thứ tự từ điển. Hoán vị thứ $k$ là gì, với $n \le 20$? Không cần liệt kê: cứ cố định số đầu tiên thì phần còn lại có $(n-1)!$ cách xếp, nên các hoán vị chia thành từng khối dài $(n-1)!$ có cùng số đầu. Tìm xem $k$ nằm ở khối nào, rồi làm tiếp như vậy với vị trí sau.

```text
Nhập:
4 10

In ra:
2 3 4 1
```

Với $n = 4$, mỗi khối dài $3! = 6$. Hoán vị thứ $10$ nằm ở khối thứ hai nên bắt đầu bằng số $2$, và là hoán vị thứ $4$ trong khối đó.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long k;
    cin >> n >> k;
    vector<int> con_lai;                     // các số chưa dùng, từ bé đến lớn
    long long giai_thua = 1;
    for (int i = 1; i <= n; i++) {
        con_lai.push_back(i);
        giai_thua = giai_thua * i;
    }

    k--;                                     // đánh số các hoán vị từ 0
    for (int i = n; i >= 1; i--) {
        giai_thua = giai_thua / i;           // độ dài mỗi khối: (i - 1)!
        int khoi = k / giai_thua;            // k nằm ở khối nào
        k = k % giai_thua;                   // vị trí bên trong khối đó
        cout << con_lai[khoi] << " ";
        con_lai.erase(con_lai.begin() + khoi);
    }
    return 0;
}
```
