---
title: Tìm kiếm nhị phân
topic: Dãy số
summary: Chia đôi vùng tìm kiếm, cả trên dãy đã sắp xếp lẫn trên chính đáp số.
keywords: binary search, chat nhi phan, lower_bound, upper_bound, nhi phan ket qua
problems: demsotslda prob3lvlc
---
Nhị phân dùng được khi câu trả lời có dạng "sai, sai, sai, đúng, đúng, đúng": có một ranh giới, bên trái toàn sai, bên phải toàn đúng. Nhìn vào giữa, bạn biết ngay ranh giới nằm ở nửa nào và bỏ được nửa còn lại.

## Trên dãy đã sắp xếp

Cho dãy tăng dần. Với mỗi số $x$, tìm vị trí đầu tiên có giá trị lớn hơn hoặc bằng $x$, không có thì in $-1$.

```text
Nhập:
6 3
1 3 3 5 8 9
3
4
10

In ra:
2
4
-1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int n, q;
int a[100005];

// Vị trí đầu tiên có giá trị >= x, không có thì trả về -1
int tim(int x) {
    int trai = 1, phai = n;       // còn phải tìm trong đoạn từ trai đến phai
    int dap_an = -1;              // chưa tìm được
    while (trai <= phai) {
        int giua = (trai + phai) / 2;
        if (a[giua] >= x) {
            dap_an = giua;        // dùng được: ghi lại
            phai = giua - 1;      // rồi thử tìm vị trí nhỏ hơn
        } else {
            trai = giua + 1;      // quá nhỏ: đáp án nằm bên phải
        }
    }
    return dap_an;
}

int main() {
    cin >> n >> q;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }
    for (int lan = 1; lan <= q; lan++) {
        int x;
        cin >> x;
        cout << tim(x) << "\n";
    }
    return 0;
}
```

Chạy tay với $x = 4$:

| `trai` | `phai` | `giua` | `a[giua]` | Làm gì |
|---|---|---|---|---|
| 1 | 6 | 3 | 3 | nhỏ hơn 4, sang phải |
| 4 | 6 | 5 | 8 | được, ghi `dap_an = 5`, thử bên trái |
| 4 | 4 | 4 | 5 | được, ghi `dap_an = 4`, thử bên trái |

Giờ `trai` là 4, `phai` là 3, hết chỗ để tìm. Đáp án là 4. Mỗi bước bỏ một nửa nên dãy một triệu số chỉ mất khoảng 20 bước.

## Hàm có sẵn của C++

- `lower_bound` tìm vị trí đầu tiên có giá trị **lớn hơn hoặc bằng** $x$.
- `upper_bound` tìm vị trí đầu tiên có giá trị **lớn hơn** $x$.

Đi cùng nhau, chúng đếm được có bao nhiêu số bằng $x$:

```text
Nhập:
6 3
5 3 9 1 3 8

In ra:
1 so nho hon
2 so bang nhau
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[100005];

int main() {
    int n, x;
    cin >> n >> x;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }
    sort(a + 1, a + n + 1);      // phải sắp xếp trước

    // Hàm trả về con trỏ, trừ đi a thì được chỉ số
    int dau = lower_bound(a + 1, a + n + 1, x) - a;   // số đầu tiên >= x
    int sau = upper_bound(a + 1, a + n + 1, x) - a;   // số đầu tiên > x

    cout << dau - 1 << " so nho hon\n";
    cout << sau - dau << " so bang nhau\n";
    return 0;
}
```

Với `set` và `map`, phải gọi `s.lower_bound(x)`. Viết `lower_bound(s.begin(), s.end(), x)` vẫn chạy đúng nhưng mất $O(n)$ mỗi lần, và bạn sẽ bị TLE.

## Trên đáp số

Nhiều bài hỏi "giá trị lớn nhất mà vẫn làm được việc gì đó". Nếu làm được với một giá trị thì cũng làm được với mọi giá trị nhỏ hơn, bạn có thể đoán đáp số rồi kiểm tra.

Ví dụ: có $n$ thanh gỗ, cần cắt ra ít nhất $k$ đoạn dài bằng nhau, độ dài là số nguyên. Hỏi mỗi đoạn dài nhất là bao nhiêu? Không cắt nổi $k$ đoạn thì in $0$.

```text
Nhập:
3 5
10 7 4

In ra:
3
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int n;
long long k;
long long a[100005];

// Mỗi đoạn dài do_dai thì có cắt được ít nhất k đoạn không?
bool cat_duoc(long long do_dai) {
    long long so_doan = 0;
    for (int i = 1; i <= n; i++) {
        so_doan += a[i] / do_dai;       // thanh thứ i cắt được bấy nhiêu đoạn
    }
    return so_doan >= k;
}

int main() {
    cin >> n >> k;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    long long trai = 1, phai = 1000000000;   // đáp số nằm trong khoảng này
    long long dap_an = 0;
    while (trai <= phai) {
        long long giua = (trai + phai) / 2;
        if (cat_duoc(giua)) {
            dap_an = giua;          // cắt được: ghi lại, thử dài hơn
            trai = giua + 1;
        } else {
            phai = giua - 1;        // không được: phải ngắn lại
        }
    }
    cout << dap_an;
    return 0;
}
```

Hàm `cat_duoc` mất $O(n)$ và được gọi khoảng 30 lần. Đổi bài toán thì chỉ cần viết lại hàm này, phần nhị phân giữ nguyên.

## Một khuôn cho mọi bài

| Cần tìm | Khi `giua` dùng được | Khi `giua` không dùng được |
|---|---|---|
| Giá trị **lớn nhất** dùng được | `dap_an = giua; trai = giua + 1;` | `phai = giua - 1;` |
| Giá trị **nhỏ nhất** dùng được | `dap_an = giua; phai = giua - 1;` | `trai = giua + 1;` |

Vòng lặp nào cũng bỏ `giua` ra khỏi vùng tìm, nên vùng tìm luôn nhỏ lại và chương trình không bao giờ lặp vô hạn. Số lớn cỡ $10^{18}$ thì viết `giua = trai + (phai - trai) / 2` để phép cộng không tràn.

## Trên số thực

Số thực thì không có "giá trị kế tiếp", nên đừng dừng theo điều kiện `phai - trai > 1e-9`, nó có thể không bao giờ dừng. Lặp cố định 100 lần là đủ cho mọi bài. Ví dụ tìm cạnh của hình lập phương có thể tích $V$:

```text
Nhập:
27

In ra:
3.000000
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    double V;
    cin >> V;

    // V không quá 10^18 nên cạnh không quá 10^6
    double trai = 0, phai = 1000000;
    for (int lan = 1; lan <= 100; lan++) {
        double giua = (trai + phai) / 2;
        if (giua * giua * giua >= V) {
            phai = giua;                   // đủ lớn rồi: thử nhỏ hơn
        } else {
            trai = giua;                   // chưa đủ: phải lớn hơn
        }
    }
    cout << fixed << setprecision(6) << phai;
    return 0;
}
```
