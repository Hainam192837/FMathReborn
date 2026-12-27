---
title: Độ phức tạp: nhìn giới hạn, đoán thuật toán
topic: Nền tảng
summary: Ước lượng số phép tính trước khi viết code, để biết cách làm có kịp giờ không.
keywords: big o, do phuc tap, tle, gioi han
problems: fmtongdoan demsotslda
---
Trước khi viết code, hãy trả lời một câu: với dữ liệu lớn nhất trong đề, chương trình phải làm khoảng bao nhiêu phép tính? Máy chấm làm được chừng $10^8$ phép tính đơn giản mỗi giây với C++, còn Python chậm hơn vài chục lần.

## Bảng tra nhanh

Giả sử giới hạn thời gian là 1 giây và viết bằng C++.

| Giới hạn của $n$ | Độ phức tạp chịu được | Thường là |
|---|---|---|
| $n \le 10$ | $O(n!)$ | Thử mọi hoán vị |
| $n \le 20$ | $O(2^n \cdot n)$ | Thử mọi tập con, bitmask |
| $n \le 400$ | $O(n^3)$ | Floyd, quy hoạch động ba vòng lặp |
| $n \le 5000$ | $O(n^2)$ | Hai vòng lặp, quy hoạch động hai chiều |
| $n \le 10^6$ | $O(n \log n)$ | Sắp xếp, nhị phân, `set`, `map` |
| $n \le 10^7$ | $O(n)$ | Một vòng lặp, sàng nguyên tố |
| $n \le 10^{14}$ | $O(\sqrt n)$ | Duyệt ước, phân tích thừa số |
| $n \le 10^{18}$ | $O(\log n)$ hoặc $O(1)$ | Luỹ thừa nhanh, công thức |

Bảng này dùng theo chiều ngược lại cũng rất lợi: đề cho $n \le 2 \cdot 10^5$ nghĩa là người ra đề đang chờ một lời giải $O(n \log n)$, đừng mất thời gian với hai vòng lặp lồng nhau.

## Đếm số phép tính từ code

**Một vòng lặp** từ $1$ đến $n$ làm $n$ lần, viết là $O(n)$:

```cpp
// Tính tổng cả dãy
long long tong = 0;
for (int i = 1; i <= n; i++) {
    tong += a[i];
}
```

**Hai vòng lặp lồng nhau** thì nhân. Đoạn dưới xét mọi cặp, khoảng $n^2 / 2$ lần. Khi viết độ phức tạp ta bỏ hằng số đi, còn $O(n^2)$:

```cpp
// Đếm số cặp có tổng bằng x
int so_cap = 0;
for (int i = 1; i <= n; i++) {
    for (int j = i + 1; j <= n; j++) {
        if (a[i] + a[j] == x) {
            so_cap++;
        }
    }
}
```

**Mỗi bước chia đôi** thì rất nhanh về $1$, viết là $O(\log n)$:

```cpp
// Chia đôi n mấy lần thì về 1?
int so_buoc = 0;
while (n > 1) {
    n = n / 2;
    so_buoc++;
}
```

Với $n = 10^6$, vòng lặp này chạy 19 lần. Với $n = 10^{18}$ cũng chỉ 59 lần, nên $\log$ gần như miễn phí.

Nhiều đoạn code **nối tiếp nhau** thì cộng, và chỉ giữ số hạng lớn nhất: $O(n) + O(n^2) = O(n^2)$.

## Chỗ dễ đếm nhầm

Đoạn dưới cũng có hai vòng lặp lồng nhau, nhưng không phải $O(n^2)$. Nó đếm xem mỗi số từ $1$ đến $n$ có bao nhiêu ước.

```text
Nhập:
10

In ra:
1 2 2 3 2 4 2 4 3 4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int so_uoc[1000005];   // so_uoc[x] = số ước của x

int main() {
    int n;
    cin >> n;

    for (int i = 1; i <= n; i++) {
        // i là ước của các số i, 2i, 3i, ...
        for (int boi = i; boi <= n; boi += i) {
            so_uoc[boi]++;
        }
    }

    for (int x = 1; x <= n; x++) {
        cout << so_uoc[x] << " ";
    }
    return 0;
}
```

Vòng trong mỗi lần nhảy $i$ đơn vị, nên $i$ càng lớn thì càng ít bước: $n + n/2 + n/3 + \dots + 1$, tức $O(n \log n)$. Với $n = 10^6$ chỉ khoảng 14 triệu bước, chạy rất nhanh.

Ngược lại, có những phép trông như một bước nhưng không phải:

- `s = s + c` với xâu dài sẽ chép lại cả xâu, lặp $n$ lần là $O(n^2)$. Hãy dùng `s += c`.
- `v.erase(v.begin())` dồn cả dãy lên một ô, mất $O(n)$.
- Truyền `vector` vào hàm mà quên dấu `&` thì mỗi lần gọi chép lại toàn bộ.

## Bộ nhớ

Một `int` chiếm 4 byte, một `long long` chiếm 8 byte. Mảng $10^6$ số `int` tốn 4 MB, mảng hai chiều $5000 \times 5000$ số `int` tốn 100 MB. Đề cho 256 MB thì mảng $10^4 \times 10^4$ số `int` (400 MB) chắc chắn không vừa.
