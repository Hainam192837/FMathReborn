---
title: Nhận ra dãy số, tìm số thứ n
topic: Số và dãy số
summary: Tính vài số đầu rồi đoán công thức, và tìm số thứ n của dãy bậc hai, dãy lặp lại, vòng tròn loại dần.
keywords: day so, so hang thu n, quy luat, fibonacci, catalan, josephus, chu ky, thap ha noi, cau thang, sequence
problems: fmdantho hsg9hcm17a hsg12la12c hsg11qn22a hsg9py21c hsg12hnam11a hsg9lc20e
---
Gặp bài đếm khó, hãy tính đáp số cho $n = 1, 2, 3, 4, 5$ bằng tay hoặc bằng một chương trình chậm. Nhiều khi các đáp số đó tạo thành một dãy quen mặt.

## Những dãy hay gặp

| Các số đầu tiên | Số thứ $n$ | Hay gặp khi |
|---|---|---|
| 1, 3, 6, 10, 15 | $\dfrac{n(n+1)}{2}$ | xếp hình tam giác, đếm cặp trong $n + 1$ người |
| 1, 4, 9, 16, 25 | $n^2$ | cộng $n$ số lẻ đầu tiên |
| 1, 2, 4, 8, 16 | $2^{n-1}$ | tách $n$ thành tổng các số dương, có kể thứ tự |
| 1, 3, 7, 15, 31 | $2^n - 1$ | số bước chuyển $n$ đĩa của Tháp Hà Nội, số tập con khác rỗng |
| 1, 2, 6, 24, 120 | $n!$ | xếp $n$ người thành một hàng |
| 1, 2, 3, 5, 8 | tổng hai số đứng trước | lên $n$ bậc thang, mỗi bước 1 hoặc 2 bậc |
| 2, 4, 7, 11, 16 | $\dfrac{n(n+1)}{2} + 1$ | $n$ nhát cắt thẳng chia bánh thành nhiều nhất bao nhiêu phần |
| 1, 2, 5, 14, 42 | $\dfrac{C(2n,\ n)}{n + 1}$ | dãy ngoặc đúng có $n$ cặp, cây nhị phân có $n$ nút |
| 0, 1, 2, 9, 44 | $(n-1) \cdot (a_{n-1} + a_{n-2})$ | $n$ người đổi chỗ, không ai ngồi lại chỗ cũ |

Đừng vội tin vài số đầu. Dãy $1, 2, 4, 8, 16$ có thể đi tiếp bằng $31$ chứ không phải $32$: đó là số phần nhiều nhất của hình tròn khi nối mọi cặp trong $n$ điểm trên đường tròn. Tính thêm vài số nữa bằng chương trình chậm rồi hãy viết công thức.

## Đoán công thức bằng cách lấy hiệu

Viết các số thành một hàng, bên dưới ghi hiệu của hai số liền nhau, rồi lại lấy hiệu của hàng mới:

```text
2   4   7   11   16      dãy số
  2   3   4    5         hiệu
    1   1    1           hiệu của hiệu
```

- Hàng "hiệu" toàn số bằng nhau, đều là $d$: dãy là cấp số cộng, số thứ $n$ bằng $a_1 + (n-1) \cdot d$.
- Hàng "hiệu của hiệu" toàn số bằng nhau: dãy là bậc hai. Gọi $d$ là số đầu tiên của hàng "hiệu", $e$ là số của hàng "hiệu của hiệu", thì số thứ $n$ bằng

$$a_1 + (n-1) \cdot d + \frac{(n-1)(n-2)}{2} \cdot e$$

Chương trình này nhận ba số đầu của một dãy bậc hai và tìm số thứ $n$:

```text
Nhập:
2 4 7
100

In ra:
5051
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long a1, a2, a3, n;
    cin >> a1 >> a2 >> a3 >> n;
    long long d = a2 - a1;                       // hiệu đầu tiên
    long long e = (a3 - a2) - (a2 - a1);         // hiệu của hiệu
    cout << a1 + (n - 1) * d + (n - 1) * (n - 2) / 2 * e;
    return 0;
}
```

## Dãy chia thành nhóm

Trong dãy $1, 2, 2, 3, 3, 3, 4, 4, 4, 4, \dots$ số $x$ được viết $x$ lần. Số thứ $k$ là số mấy, với $k$ đến $10^{18}$?

Viết xong nhóm của số $x$ thì có tất cả $1 + 2 + \dots + x$ số, tức là $\dfrac{x(x+1)}{2}$ số. Vậy cần tìm $x$ nhỏ nhất để tổng này đạt tới $k$. Ước lượng $x$ bằng căn bậc hai, rồi chỉnh lại cho đúng:

```text
Nhập:
8

In ra:
4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long k;
    cin >> k;
    long long x = sqrt(2.0 * k);             // gần đúng, có thể lệch một hai đơn vị
    while (x * (x + 1) / 2 >= k) {           // còn thừa thì lùi
        x--;
    }
    while (x * (x + 1) / 2 < k) {            // chưa đủ thì tiến
        x++;
    }
    cout << x;
    return 0;
}
```

Các dãy chia nhóm khác cũng làm như vậy: tìm công thức cho **vị trí cuối của nhóm thứ $x$**, rồi tìm nhóm đầu tiên chứa vị trí $k$. Không đoán được bằng căn thì dùng [tìm kiếm nhị phân](/wiki/tim-kiem-nhi-phan/).

## Dãy lặp lại

Nếu mỗi số chỉ phụ thuộc số ngay trước nó, và các số không vượt quá một giới hạn nhỏ, thì sớm muộn dãy cũng lặp lại. Tìm được chu kỳ là tính được số thứ $10^{18}$.

Ví dụ: số đầu tiên là $x$, mỗi số sau bằng số trước nhân $a$, cộng $c$, rồi chia lấy dư cho $m$ (với $m \le 10^6$, $x < m$). In số thứ $n$.

```text
Nhập:
1 3 2 7
100

In ra:
4
```

Dãy là $1, 5, 3, 4, 0, 2, 1, 5, \dots$ Chu kỳ dài $6$, và số thứ $100$ trùng với số thứ $4$.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long day_so[1000005];       // day_so[i] = số thứ i của dãy
int vi_tri[1000005];             // vi_tri[v] = lần đầu gặp giá trị v, 0 là chưa gặp

int main() {
    long long x, a, c, m, n;
    cin >> x >> a >> c >> m >> n;

    int i = 1;
    while (vi_tri[x] == 0) {     // chưa gặp giá trị này thì ghi lại rồi đi tiếp
        vi_tri[x] = i;
        day_so[i] = x;
        x = (x * a + c) % m;
        i++;
    }

    int dau = vi_tri[x];         // chỗ bắt đầu lặp
    int chu_ky = i - dau;
    if (n >= dau) {
        n = dau + (n - dau) % chu_ky;        // bỏ đi các chu kỳ trọn vẹn
    }
    cout << day_so[n];
    return 0;
}
```

Phần đầu dãy có thể không nằm trong chu kỳ, nên phải nhớ chỗ bắt đầu lặp chứ không lấy `n % chu_ky` ngay.

## Vòng tròn loại dần

$n$ bạn đứng thành vòng tròn, đánh số từ $1$ đến $n$. Bắt đầu đếm từ bạn $1$, đếm đến $k$ thì bạn đó ra khỏi vòng, rồi đếm lại từ bạn kế tiếp. Ai ở lại cuối cùng? Đây là bài toán **Josephus**.

Đi ngược từ vòng tròn nhỏ lên vòng tròn lớn, và tạm đánh số từ $0$. Vòng có một bạn thì bạn ở lại là số $0$. Trong vòng có $i$ bạn, sau khi một bạn ra thì việc đếm bắt đầu lại từ chỗ cách chỗ cũ $k$ bước. Vậy vị trí cần tìm bằng vị trí của vòng $i - 1$ bạn cộng thêm $k$, đi quá thì vòng lại từ đầu.

```text
Nhập:
7 3

In ra:
4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long n, k;
    cin >> n >> k;
    long long vi_tri = 0;                // vòng tròn có 1 bạn
    for (int i = 2; i <= n; i++) {
        vi_tri = (vi_tri + k) % i;       // vòng tròn có i bạn
    }
    cout << vi_tri + 1;                  // trở lại cách đánh số từ 1
    return 0;
}
```

Khi $k = 2$ có công thức luôn: lấy $n$ trừ luỹ thừa lớn nhất của $2$ không vượt quá $n$, nhân $2$ rồi cộng $1$. Với $n = 7$ được $(7 - 4) \cdot 2 + 1 = 7$.

## Vài điều về dãy Fibonacci

Lấy $F_1 = F_2 = 1$, mỗi số sau bằng tổng hai số trước.

- $F_1 + F_2 + \dots + F_n = F_{n+2} - 1$
- $F_{92}$ là số Fibonacci lớn nhất còn vừa `long long`. Từ $0$ đến $10^{18}$ chỉ có chưa đến $90$ số Fibonacci, nên cứ sinh hết ra mà duyệt.
- ƯCLN của $F_m$ và $F_n$ là số Fibonacci thứ $g$, với $g$ là ƯCLN của $m$ và $n$.
- Số nguyên dương nào cũng tách được thành tổng ít số Fibonacci nhất bằng cách tham lam: luôn trừ đi số Fibonacci lớn nhất không vượt quá phần còn lại.
- Cần số thứ $10^{18}$ (lấy dư) thì dùng [luỹ thừa ma trận](/wiki/luy-thua-nhanh/).
