---
title: Thư viện algorithm của C++
topic: C++
summary: Sắp xếp, tìm kiếm, đếm, đảo, xoay. Những hàm thay được cả một vòng lặp.
keywords: sort, stable_sort, unique, reverse, next_permutation, accumulate, nth_element, rotate, max_element, iota, count, fill
---
## Chỉ cho hàm biết làm trên đoạn nào

Mọi hàm ở đây đều cần hai vị trí: **đầu đoạn**, và **ngay sau cuối đoạn**.

| Dãy của bạn | Viết |
|---|---|
| Mảng, dùng từ `a[1]` đến `a[n]` | `a + 1, a + n + 1` |
| Mảng, dùng từ `a[0]` đến `a[n - 1]` | `a, a + n` |
| `vector<int> a` | `a.begin(), a.end()` |

Các ví dụ dưới đây dùng mảng từ `a[1]` đến `a[n]`.

## Sắp xếp

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n = 5;
    int a[6] = {0, 5, 2, 9, 2, 7};              // bỏ ô 0, dãy là 5 2 9 2 7

    sort(a + 1, a + n + 1);                     // tăng dần: 2 2 5 7 9
    for (int i = 1; i <= n; i++) {
        cout << a[i] << " ";
    }
    cout << "\n";

    sort(a + 1, a + n + 1, greater<int>());     // giảm dần: 9 7 5 2 2
    for (int i = 1; i <= n; i++) {
        cout << a[i] << " ";
    }
    return 0;
}
```

Muốn xếp theo tiêu chí riêng thì viết hàm so sánh. Ví dụ xếp các bạn theo điểm giảm dần, cùng điểm thì theo tên:

```text
Nhập:
3
Chi 9
An 7
Binh 9

In ra:
Binh 9
Chi 9
An 7
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct HocSinh {
    string ten;
    int diem;
};

// x có phải đứng trước y không?
bool dung_truoc(HocSinh x, HocSinh y) {
    if (x.diem != y.diem) {
        return x.diem > y.diem;        // điểm cao đứng trước
    }
    return x.ten < y.ten;              // cùng điểm thì theo tên
}

HocSinh lop[100005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> lop[i].ten >> lop[i].diem;
    }
    sort(lop + 1, lop + n + 1, dung_truoc);
    for (int i = 1; i <= n; i++) {
        cout << lop[i].ten << " " << lop[i].diem << "\n";
    }
    return 0;
}
```

- `stable_sort` dùng y như `sort`, nhưng các phần tử bằng nhau giữ nguyên thứ tự ban đầu.
- Chỉ cần số nhỏ thứ $k$ thì `nth_element(a + 1, a + k, a + n + 1)` nhanh hơn sắp xếp cả dãy. Xong rồi thì `a[k]` đúng là số nhỏ thứ $k$, các ô khác không theo thứ tự.

## Lớn nhất, nhỏ nhất, tổng, đếm

```cpp
#include <bits/stdc++.h>
using namespace std;

bool la_so_chan(int x) {
    return x % 2 == 0;
}

int main() {
    int n = 5;
    int a[6] = {0, 5, 2, 9, 2, 7};                          // dãy là 5 2 9 2 7

    cout << *max_element(a + 1, a + n + 1) << "\n";         // 9: số lớn nhất
    cout << *min_element(a + 1, a + n + 1) << "\n";         // 2: số nhỏ nhất
    cout << max_element(a + 1, a + n + 1) - a << "\n";      // 3: vị trí số lớn nhất
    cout << accumulate(a + 1, a + n + 1, 0LL) << "\n";      // 25: tổng
    cout << count(a + 1, a + n + 1, 2) << "\n";             // 2: có hai số 2
    cout << count_if(a + 1, a + n + 1, la_so_chan) << "\n"; // 2: có hai số chẵn
    cout << max({4, 8, 6}) << "\n";                         // 8: nhiều số cùng lúc
    return 0;
}
```

`max_element` trả về **vị trí** của số lớn nhất. Thêm dấu `*` ở trước thì được chính số đó, trừ đi `a` thì được chỉ số. Trong `accumulate`, nhớ viết `0LL`: viết `0` thì nó cộng bằng `int` và có thể tràn.

## Tìm trong dãy đã sắp xếp

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n = 5;
    int a[6] = {0, 2, 4, 4, 7, 9};                       // đã tăng dần: 2 4 4 7 9

    cout << binary_search(a + 1, a + n + 1, 4) << "\n";  // 1: có số 4
    cout << binary_search(a + 1, a + n + 1, 5) << "\n";  // 0: không có số 5

    // Vị trí đầu tiên có số >= 4
    cout << lower_bound(a + 1, a + n + 1, 4) - a << "\n";  // 2

    // Vị trí đầu tiên có số > 4
    cout << upper_bound(a + 1, a + n + 1, 4) - a << "\n";  // 4
    return 0;
}
```

Không có số nào thoả mãn thì vị trí trả về là `n + 1`, và không được lấy giá trị ở đó. Xem thêm [tìm kiếm nhị phân](/wiki/tim-kiem-nhi-phan/).

## Bỏ phần tử trùng

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n = 6;
    int a[7] = {0, 3, 1, 3, 2, 1, 3};               // dãy là 3 1 3 2 1 3

    sort(a + 1, a + n + 1);                    // 1 1 2 3 3 3

    // Dồn các số khác nhau lên đầu, rồi đếm xem còn mấy số
    n = unique(a + 1, a + n + 1) - (a + 1);    // 3

    for (int i = 1; i <= n; i++) {
        cout << a[i] << " ";                        // 1 2 3
    }
    return 0;
}
```

`unique` chỉ bỏ các số trùng **đứng cạnh nhau**, nên phải sắp xếp trước. Với `vector` thì viết:

```cpp
sort(a.begin(), a.end());
a.erase(unique(a.begin(), a.end()), a.end());       // xoá luôn phần thừa ở cuối
```

## Thay đổi cả dãy

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[6] = {0, 1, 2, 3, 4, 5};           // dãy là 1 2 3 4 5
int n = 5;

void in_day() {
    for (int i = 1; i <= n; i++) {
        cout << a[i] << " ";
    }
    cout << "\n";
}

int main() {
    reverse(a + 1, a + n + 1);           // đảo ngược
    in_day();                            // 5 4 3 2 1

    rotate(a + 1, a + 3, a + n + 1);     // a[3] lên đầu, hai số trước nó về cuối
    in_day();                            // 3 2 1 5 4

    swap(a[1], a[5]);                    // đổi chỗ hai ô
    in_day();                            // 4 2 1 5 3

    next_permutation(a + 1, a + n + 1);  // cách xếp kế tiếp theo thứ tự từ điển
    in_day();                            // 4 2 3 1 5

    fill(a + 1, a + n + 1, 7);           // gán mọi ô bằng 7
    in_day();                            // 7 7 7 7 7
    return 0;
}
```

`next_permutation` trả về `false` khi đã tới cách xếp cuối cùng, xem cách dùng ở trang [đệ quy và quay lui](/wiki/de-quy-quay-lui/).

## Bẫy

- `memset(a, 1, sizeof a)` không gán các số bằng $1$, vì nó gán từng byte. Chỉ dùng `memset` với $0$ và $-1$, còn lại dùng `fill`.
- Hàm so sánh phải trả về `false` khi hai phần tử bằng nhau. Dùng `<`, không dùng `<=`.
- `max(a, b)` cần hai số cùng kiểu. `max(x, 0)` với `x` kiểu `long long` không dịch được, viết `max(x, 0LL)`.
- `random_shuffle` đã bị bỏ từ C++17. Muốn trộn ngẫu nhiên thì dùng `shuffle`.
