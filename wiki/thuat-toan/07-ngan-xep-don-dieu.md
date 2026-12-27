---
title: Ngăn xếp và hàng đợi đơn điệu
topic: Dãy số
summary: Tìm phần tử lớn hơn gần nhất, và giá trị nhỏ nhất của mọi cửa sổ, đều trong O(n).
keywords: monotonic stack, deque, stack, sliding window minimum, phan tu lon hon gan nhat, histogram
problems: diuongbia1
---
Ý tưởng chung: bỏ ngay những phần tử chắc chắn không bao giờ dùng tới nữa. Những gì còn lại tự nhiên có thứ tự.

## Số lớn hơn gần nhất bên phải

Với mỗi số trong dãy, tìm số đầu tiên bên phải lớn hơn nó. Không có thì in $-1$.

```text
Nhập:
5
2 5 3 1 4

In ra:
5 -1 4 4 -1
```

Hãy tưởng tượng các số đang **xếp hàng chờ** một số lớn hơn mình. Khi số mới đến, mọi số đang chờ mà nhỏ hơn nó đều có đáp án và rời hàng.

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[1000005];
int dap_an[1000005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        dap_an[i] = -1;
    }

    stack<int> dang_cho;              // vị trí của các số chưa có đáp án
    for (int i = 1; i <= n; i++) {
        // Số nào ở đỉnh ngăn xếp nhỏ hơn a[i] thì đáp án của nó là a[i]
        while (!dang_cho.empty() && a[dang_cho.top()] < a[i]) {
            int vi_tri = dang_cho.top();
            dap_an[vi_tri] = a[i];
            dang_cho.pop();
        }
        dang_cho.push(i);             // giờ đến lượt a[i] chờ
    }

    for (int i = 1; i <= n; i++) {
        cout << dap_an[i] << " ";
    }
    return 0;
}
```

Chạy tay với ví dụ:

| Số mới | Số nào có đáp án | Còn đang chờ |
|---|---|---|
| 2 | | 2 |
| 5 | 2 nhận 5 | 5 |
| 3 | | 5, 3 |
| 1 | | 5, 3, 1 |
| 4 | 1 nhận 4, 3 nhận 4 | 5, 4 |

Hết dãy mà 5 và 4 vẫn chờ, đáp án của chúng là $-1$. Các số đang chờ luôn giảm dần từ đáy lên đỉnh, nên chỉ cần nhìn số ở đỉnh. Mỗi số vào ngăn xếp một lần và ra nhiều nhất một lần, tổng cộng $O(n)$.

## Hình chữ nhật lớn nhất trong biểu đồ cột

Có $n$ cột đứng sát nhau, mỗi cột rộng $1$. Tìm hình chữ nhật lớn nhất nằm trọn trong các cột.

```text
Nhập:
6
2 1 5 6 2 3

In ra:
10
```

Với mỗi cột, lấy đúng chiều cao của nó rồi kéo sang hai bên cho tới khi gặp cột thấp hơn. Vậy chỉ cần biết cột thấp hơn gần nhất ở bên trái và bên phải. Ở ví dụ, cột cao 5 kéo được sang cột cao 6, được $5 \cdot 2 = 10$.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long cao[1000005];
int trai[1000005];       // cột thấp hơn gần nhất bên trái, không có thì là 0
int phai[1000005];       // cột thấp hơn gần nhất bên phải, không có thì là n + 1

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> cao[i];
    }

    // Đi từ trái sang phải để tìm trai[i]
    stack<int> cot;
    for (int i = 1; i <= n; i++) {
        while (!cot.empty() && cao[cot.top()] >= cao[i]) {
            cot.pop();                // cột này cao hơn hoặc bằng, bỏ đi
        }
        if (cot.empty()) {
            trai[i] = 0;
        } else {
            trai[i] = cot.top();      // cột còn lại ở đỉnh thấp hơn cột i
        }
        cot.push(i);
    }

    // Đi từ phải sang trái để tìm phai[i], cách làm y hệt
    while (!cot.empty()) {
        cot.pop();
    }
    for (int i = n; i >= 1; i--) {
        while (!cot.empty() && cao[cot.top()] >= cao[i]) {
            cot.pop();
        }
        if (cot.empty()) {
            phai[i] = n + 1;
        } else {
            phai[i] = cot.top();
        }
        cot.push(i);
    }

    // Hình chữ nhật cao cao[i] trải từ trai[i] + 1 đến phai[i] - 1
    long long lon_nhat = 0;
    for (int i = 1; i <= n; i++) {
        long long rong = phai[i] - trai[i] - 1;
        lon_nhat = max(lon_nhat, cao[i] * rong);
    }
    cout << lon_nhat;
    return 0;
}
```

## Giá trị nhỏ nhất của mọi cửa sổ dài k

Cho dãy $n$ số, in số nhỏ nhất trong từng nhóm $k$ số liền nhau.

```text
Nhập:
6 3
4 2 5 1 3 6

In ra:
2 1 1 1
```

Lần này phải bỏ được ở cả hai đầu nên dùng `deque`: bỏ ở cuối những số không còn cơ hội, bỏ ở đầu số đã ra khỏi cửa sổ.

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[1000005];

int main() {
    int n, k;
    cin >> n >> k;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    deque<int> ung_vien;      // vị trí các số còn có thể là số nhỏ nhất
    for (int i = 1; i <= n; i++) {
        // a[i] đến sau và nhỏ hơn hoặc bằng: các số này hết cơ hội
        while (!ung_vien.empty() && a[ung_vien.back()] >= a[i]) {
            ung_vien.pop_back();
        }
        ung_vien.push_back(i);

        // Cửa sổ bây giờ là từ i - k + 1 đến i. Số đứng đầu còn trong đó không?
        if (ung_vien.front() < i - k + 1) {
            ung_vien.pop_front();
        }

        // Đã đủ k số thì số nhỏ nhất đứng đầu hàng
        if (i >= k) {
            cout << a[ung_vien.front()] << " ";
        }
    }
    return 0;
}
```

Vì sao số ở cuối hết cơ hội khi nó lớn hơn hoặc bằng `a[i]`? Vì `a[i]` vừa nhỏ hơn hoặc bằng, vừa ở lại trong cửa sổ lâu hơn nó.
