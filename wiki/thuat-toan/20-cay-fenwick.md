---
title: Cây Fenwick (BIT)
topic: Cấu trúc dữ liệu
summary: Vừa sửa từng phần tử vừa hỏi tổng một đoạn, mỗi việc O(log n), chỉ với vài dòng code.
keywords: fenwick, bit, binary indexed tree, nghich the, inversion, cap nhat
---
[Mảng cộng dồn](/wiki/mang-cong-don/) trả lời tổng một đoạn ngay lập tức, nhưng sửa một phần tử thì phải tính lại cả mảng. Cây Fenwick làm cả hai việc trong $O(\log n)$.

## Ý tưởng

Mỗi ô của cây giữ sẵn tổng của một nhóm số đứng liền nhau. Với 8 phần tử:

```text
ô 1 giữ: a1
ô 2 giữ: a1 a2
ô 3 giữ:       a3
ô 4 giữ: a1 a2 a3 a4
ô 5 giữ:             a5
ô 6 giữ:             a5 a6
ô 7 giữ:                   a7
ô 8 giữ: a1 a2 a3 a4 a5 a6 a7 a8
```

- **Hỏi tổng 7 số đầu**: lấy ô 7 (a7), ô 6 (a5 a6) và ô 4 (a1 đến a4). Chỉ ba ô.
- **Sửa a5**: các ô có chứa a5 là 5, 6 và 8. Cũng chỉ ba ô.

Đi từ ô này sang ô kia nhờ phép tính `i & -i`, cho biết ô `i` giữ mấy số. Khi hỏi thì lùi lại ngần ấy: 7 → 6 → 4 → 0. Khi sửa thì tiến lên ngần ấy: 5 → 6 → 8.

## Sửa một phần tử, hỏi tổng một đoạn

Lệnh `1 i x` là cộng thêm $x$ vào phần tử thứ $i$. Lệnh `2 trai phai` là hỏi tổng từ vị trí `trai` đến vị trí `phai`.

```text
Nhập:
5 4
1 2 3 4 5
2 2 4
1 3 10
2 2 4
2 1 5

In ra:
9
19
25
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int n, q;
long long cay[1000005];

// Cộng thêm x vào phần tử thứ i
void cong(int i, long long x) {
    while (i <= n) {
        cay[i] += x;          // ô này có chứa phần tử i
        i += i & -i;          // tới ô kế tiếp cũng chứa nó
    }
}

// Tổng của i phần tử đầu tiên
long long tong_dau(int i) {
    long long tong = 0;
    while (i > 0) {
        tong += cay[i];       // lấy cả nhóm mà ô này giữ
        i -= i & -i;          // lùi về trước nhóm đó
    }
    return tong;
}

int main() {
    cin >> n >> q;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        cong(i, x);           // ban đầu cây toàn số 0, cộng dần từng phần tử vào
    }

    for (int lan = 1; lan <= q; lan++) {
        int lenh;
        cin >> lenh;
        if (lenh == 1) {
            int i;
            long long x;
            cin >> i >> x;
            cong(i, x);
        } else {
            int trai, phai;
            cin >> trai >> phai;
            cout << tong_dau(phai) - tong_dau(trai - 1) << "\n";
        }
    }
    return 0;
}
```

**Phải đánh số từ 1.** Gọi `cong(0, x)` là lặp vô hạn, vì `0 & -0` bằng $0$ nên `i` đứng yên mãi.

Đề yêu cầu **gán** phần tử thứ $i$ thành $x$ thì cộng phần chênh lệch: `cong(i, x - a[i])`, rồi nhớ cập nhật `a[i] = x`.

## Đếm nghịch thế

Nghịch thế là một cặp số đứng ngược thứ tự: số đứng trước lớn hơn số đứng sau. Đi từ trái sang phải, với mỗi số hãy hỏi: trong các số đã gặp, có bao nhiêu số lớn hơn nó?

```text
Nhập:
5
3 1 4 1 2

In ra:
5
```

Năm cặp đó là (3, 1), (3, 1), (3, 2), (4, 1) và (4, 2).

```cpp
#include <bits/stdc++.h>
using namespace std;

int n;
int a[1000005];
int sap[1000005];             // bản chép của a, đã sắp xếp
long long cay[1000005];       // đếm xem mỗi thứ hạng đã gặp mấy lần

void cong(int i, long long x) {
    while (i <= n) {
        cay[i] += x;
        i += i & -i;
    }
}

long long tong_dau(int i) {
    long long tong = 0;
    while (i > 0) {
        tong += cay[i];
        i -= i & -i;
    }
    return tong;
}

int main() {
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        sap[i] = a[i];
    }

    // Bước 1: thay mỗi số bằng thứ hạng của nó, từ 1 đến n
    sort(sap + 1, sap + n + 1);
    for (int i = 1; i <= n; i++) {
        a[i] = lower_bound(sap + 1, sap + n + 1, a[i]) - sap;
    }

    // Bước 2: đi từ trái sang phải
    long long dap_an = 0;
    for (int i = 1; i <= n; i++) {
        long long da_gap = i - 1;                    // có mấy số đứng trước
        long long khong_lon_hon = tong_dau(a[i]);    // trong đó mấy số <= a[i]
        dap_an += da_gap - khong_lon_hon;
        cong(a[i], 1);                               // ghi nhận đã gặp a[i]
    }
    cout << dap_an;
    return 0;
}
```

Bước 1 gọi là **nén số**, rất hay dùng: khi chỉ cần biết số nào lớn hơn số nào, các số đến $10^9$ thu về còn từ $1$ đến $n$, vừa đủ làm chỉ số của cây.

## Cộng cả đoạn, hỏi một phần tử

Giữ hai hàm `cong` và `tong_dau`, nhưng dùng cây trên [mảng hiệu](/wiki/mang-cong-don/). Cộng $x$ vào cả đoạn từ `trai` đến `phai`:

```cpp
cong(trai, x);              // từ vị trí trai trở đi: thêm x
cong(phai + 1, -x);         // từ vị trí phai + 1 trở đi: trả lại x
```

Khi đó giá trị của phần tử thứ $i$ là `tong_dau(i)`.

## Khi nào không dùng được

Fenwick cần phép tính có thể trừ ngược lại, như tổng hoặc xor. Với nhỏ nhất, lớn nhất trên đoạn bất kỳ, hãy dùng [segment tree](/wiki/segment-tree/).
