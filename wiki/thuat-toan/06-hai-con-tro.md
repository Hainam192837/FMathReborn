---
title: Hai con trỏ và cửa sổ trượt
topic: Dãy số
summary: Hai đầu của một đoạn chỉ tiến, không lùi, nên hai vòng lặp lồng nhau vẫn chỉ mất O(n).
keywords: two pointers, sliding window, cua so truot, doan con
problems: lolpointer memaikhobo dandenna26 vuonhoa123 bangthoama prob5lvc
---
Khi đề hỏi về **đoạn con liên tiếp** và đoạn dài thêm thì điều kiện chỉ thay đổi theo một chiều (ví dụ các số đều dương nên tổng chỉ tăng), hãy nghĩ tới hai con trỏ. "Con trỏ" ở đây chỉ là hai biến `trai` và `phai`, giữ vị trí hai đầu của đoạn.

## Đoạn ngắn nhất có tổng ít nhất S

Cho dãy số **dương** và số $S \ge 1$. Tìm độ dài của đoạn liên tiếp ngắn nhất có tổng từ $S$ trở lên, không có thì in $-1$.

```text
Nhập:
6 7
2 3 1 2 4 3

In ra:
2
```

Đầu phải đi từng bước để đoạn dài ra. Khi đoạn đã đủ tổng, đầu trái đuổi theo để đoạn ngắn lại, chừng nào vẫn còn đủ.

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1000005];

int main() {
    int n;
    long long S;
    cin >> n >> S;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    int trai = 1;
    long long tong = 0;               // tổng của đoạn từ trai đến phai
    int ngan_nhat = n + 1;            // n + 1 nghĩa là chưa tìm được đoạn nào

    for (int phai = 1; phai <= n; phai++) {
        tong += a[phai];              // thêm một số vào bên phải

        while (tong >= S) {           // đoạn đang đủ tổng
            int do_dai = phai - trai + 1;
            ngan_nhat = min(ngan_nhat, do_dai);

            tong -= a[trai];          // bỏ bớt một số bên trái
            trai++;
        }
    }

    if (ngan_nhat == n + 1) {
        cout << -1;
    } else {
        cout << ngan_nhat;
    }
    return 0;
}
```

Chạy tay với ví dụ:

| Thêm số | Đoạn lúc đó | Tổng | Đoạn đủ tổng thì ghi độ dài, rồi bỏ bên trái |
|---|---|---|---|
| 2 | 2 | 2 | chưa đủ 7 |
| 3 | 2 3 | 5 | chưa đủ |
| 1 | 2 3 1 | 6 | chưa đủ |
| 2 | 2 3 1 2 | 8 | dài 4; bỏ 2 còn tổng 6 |
| 4 | 3 1 2 4 | 10 | dài 4; bỏ 3 còn 7: dài 3; bỏ 1 còn 6 |
| 3 | 2 4 3 | 9 | dài 3; bỏ 2 còn 7: dài **2**; bỏ 4 còn 3 |

Có vòng `while` trong vòng `for`, nhưng `trai` chỉ tăng và tăng nhiều nhất $n$ lần trong cả chương trình, nên tổng cộng là $O(n)$.

**Có số âm thì cách này sai**, vì thêm một số có thể làm tổng giảm. Khi đó dùng [mảng cộng dồn](/wiki/mang-cong-don/).

## Đoạn dài nhất có không quá k giá trị khác nhau

Bài "dài nhất" thì làm ngược lại: thêm bên phải, nếu đoạn bị hỏng thì bỏ bên trái cho tới khi hết hỏng, rồi mới ghi độ dài.

```text
Nhập:
7 2
1 2 1 3 3 1 1

In ra:
5
```

Đoạn dài nhất là `1 3 3 1 1`, chỉ có hai giá trị 1 và 3.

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

    map<int, int> so_lan;     // so_lan[x] = trong đoạn có mấy số x
    int so_loai = 0;          // trong đoạn có mấy giá trị khác nhau
    int trai = 1;
    int dai_nhat = 0;

    for (int phai = 1; phai <= n; phai++) {
        // Thêm a[phai] vào đoạn
        if (so_lan[a[phai]] == 0) {
            so_loai++;                    // đây là một giá trị mới
        }
        so_lan[a[phai]]++;

        // Nhiều loại quá thì bỏ dần bên trái
        while (so_loai > k) {
            so_lan[a[trai]]--;
            if (so_lan[a[trai]] == 0) {
                so_loai--;                // giá trị này không còn trong đoạn
            }
            trai++;
        }

        dai_nhat = max(dai_nhat, phai - trai + 1);
    }
    cout << dai_nhat;
    return 0;
}
```

## Đếm số đoạn thoả mãn

Muốn **đếm** các đoạn có không quá $k$ giá trị khác nhau thì giữ nguyên chương trình trên, chỉ thay dòng tính `dai_nhat`:

```cpp
so_doan += phai - trai + 1;     // so_doan kiểu long long, ban đầu bằng 0
```

Vì sao cộng ngần ấy? Khi đoạn từ `trai` đến `phai` thoả mãn thì mọi đoạn ngắn hơn, cũng kết thúc ở `phai`, đều thoả mãn. Chúng bắt đầu ở `trai`, `trai + 1`, ..., `phai`, vậy có `phai - trai + 1` đoạn.

Cần đếm đoạn có **đúng** $k$ giá trị khác nhau thì lấy số đoạn "không quá $k$" trừ số đoạn "không quá $k - 1$".

## Cửa sổ độ dài cố định

Tìm tổng lớn nhất của $k$ số đứng liền nhau. Cửa sổ trượt sang phải một ô thì thêm một số ở đầu phải và bỏ một số ở đầu trái, không phải cộng lại từ đầu.

```text
Nhập:
6 3
4 -1 2 7 -5 3

In ra:
8
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1000005];

int main() {
    int n, k;
    cin >> n >> k;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    // Cửa sổ đầu tiên: từ 1 đến k
    long long tong = 0;
    for (int i = 1; i <= k; i++) {
        tong += a[i];
    }
    long long lon_nhat = tong;

    // Trượt sang phải từng ô
    for (int i = k + 1; i <= n; i++) {
        tong += a[i];              // số vừa vào cửa sổ
        tong -= a[i - k];          // số vừa ra khỏi cửa sổ
        lon_nhat = max(lon_nhat, tong);
    }
    cout << lon_nhat;
    return 0;
}
```

## Hai con trỏ đi ngược chiều

Tìm hai số trong dãy có tổng đúng bằng $x$. Sắp xếp dãy rồi để một con trỏ ở đầu, một ở cuối.

```text
Nhập:
5 10
8 1 4 6 3

In ra:
4 6
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1000005];

int main() {
    int n;
    long long x;
    cin >> n >> x;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }
    sort(a + 1, a + n + 1);

    int trai = 1, phai = n;
    while (trai < phai) {
        long long tong = a[trai] + a[phai];
        if (tong == x) {
            cout << a[trai] << " " << a[phai];
            return 0;                   // tìm được rồi, dừng chương trình
        }
        if (tong < x) {
            trai++;                     // nhỏ quá: cần số lớn hơn
        } else {
            phai--;                     // lớn quá: cần số nhỏ hơn
        }
    }
    cout << "khong co";
    return 0;
}
```
