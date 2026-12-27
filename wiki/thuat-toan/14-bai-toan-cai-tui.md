---
title: Bài toán cái túi và đổi tiền
topic: Quy hoạch động
summary: Chọn đồ sao cho giá trị lớn nhất mà không quá sức chứa, và vì sao chiều của vòng lặp lại quan trọng.
keywords: knapsack, ba lo, cai tui, doi tien, coin change, tong tap con, subset sum
problems: chiecbalo5
---
Có $n$ món đồ, mỗi món có khối lượng và giá trị. Túi chịu được tổng khối lượng $S$. Chọn đồ để tổng giá trị lớn nhất, mỗi món chỉ có một cái.

## Cách dễ hiểu: bảng hai chiều

`tot_nhat[i][j]` là giá trị lớn nhất khi chỉ được chọn trong `i` món đầu tiên và túi chịu được `j`. Với món thứ `i` chỉ có hai khả năng:

- **Không lấy**: kết quả giống như khi chỉ có `i - 1` món, tức `tot_nhat[i - 1][j]`.
- **Lấy**: được thêm giá trị của nó, nhưng chỗ còn lại cho các món trước chỉ là `j - nang[i]`.

```text
Nhập:
3 5
2 3
3 4
4 5

In ra:
7
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int nang[1005];                    // khối lượng của từng món
long long gia[1005];               // giá trị của từng món
long long tot_nhat[1005][10005];

int main() {
    int n, S;
    cin >> n >> S;
    for (int i = 1; i <= n; i++) {
        cin >> nang[i] >> gia[i];
    }

    // Hàng 0 toàn số 0: chưa có món nào thì giá trị bằng 0
    for (int i = 1; i <= n; i++) {
        for (int j = 0; j <= S; j++) {
            tot_nhat[i][j] = tot_nhat[i - 1][j];    // không lấy món i
            if (j >= nang[i]) {                     // túi đủ chỗ cho món i
                long long neu_lay = tot_nhat[i - 1][j - nang[i]] + gia[i];
                tot_nhat[i][j] = max(tot_nhat[i][j], neu_lay);
            }
        }
    }
    cout << tot_nhat[n][S];
    return 0;
}
```

Bảng của ví dụ, mỗi hàng thêm một món:

| Túi chịu được | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Chưa có món nào | 0 | 0 | 0 | 0 | 0 | 0 |
| Thêm món nặng 2, giá 3 | 0 | 0 | 3 | 3 | 3 | 3 |
| Thêm món nặng 3, giá 4 | 0 | 0 | 3 | 4 | 4 | 7 |
| Thêm món nặng 4, giá 5 | 0 | 0 | 3 | 4 | 5 | 7 |

## Tiết kiệm bộ nhớ: bảng một chiều

Hàng `i` chỉ cần hàng `i - 1`, nên giữ một hàng rồi sửa thẳng trên đó là đủ. Chú ý vòng lặp `j` phải chạy **giảm dần**.

```text
Nhập:
3 5
2 3
3 4
4 5

In ra:
7
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// tot_nhat[j] = giá trị lớn nhất khi túi chịu được j
long long tot_nhat[1000005];

int main() {
    int n, S;
    cin >> n >> S;
    for (int i = 1; i <= n; i++) {
        int nang;
        long long gia;
        cin >> nang >> gia;
        for (int j = S; j >= nang; j--) {
            tot_nhat[j] = max(tot_nhat[j], tot_nhat[j - nang] + gia);
        }
    }
    cout << tot_nhat[S];
    return 0;
}
```

Vì sao phải giảm dần? Khi tính ô `j`, ta cần ô `j - nang` của hàng **cũ**, lúc chưa xét món này. Đi từ lớn đến nhỏ thì ô `j - nang` chưa bị sửa. Đi từ nhỏ đến lớn thì ô đó có thể đã chứa món này rồi, và món bị lấy hai lần.

Nhưng nếu đề cho mỗi món lấy **bao nhiêu cái cũng được** thì đó lại đúng là điều ta cần. Chỉ việc đổi chiều vòng lặp:

```cpp
for (int j = nang; j <= S; j++) {
    tot_nhat[j] = max(tot_nhat[j], tot_nhat[j - nang] + gia);
}
```

## Đổi tiền: ít tờ nhất

Có $n$ loại tiền, mỗi loại dùng bao nhiêu tờ cũng được. Cần ít nhất mấy tờ để được đúng $S$? Không được thì in $-1$.

```text
Nhập:
3 6
1 3 4

In ra:
2
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const int VO_CUNG = 1000000000;     // nghĩa là "không đổi được"
int it_nhat[1000005];               // it_nhat[j] = số tờ ít nhất để được đúng j

int main() {
    int n, S;
    cin >> n >> S;

    it_nhat[0] = 0;                 // số tiền 0 thì không cần tờ nào
    for (int j = 1; j <= S; j++) {
        it_nhat[j] = VO_CUNG;
    }

    for (int i = 1; i <= n; i++) {
        int to_tien;
        cin >> to_tien;
        for (int j = to_tien; j <= S; j++) {
            // Dùng thêm một tờ này, phần còn lại là j - to_tien
            it_nhat[j] = min(it_nhat[j], it_nhat[j - to_tien] + 1);
        }
    }

    if (it_nhat[S] >= VO_CUNG) {
        cout << -1;
    } else {
        cout << it_nhat[S];
    }
    return 0;
}
```

## Đổi tiền: đếm số cách

Đếm số cách để được đúng $S$, không kể thứ tự ($1 + 3$ và $3 + 1$ là một cách). In kết quả chia lấy dư cho $10^9 + 7$.

```text
Nhập:
3 6
1 3 4

In ra:
4
```

Bốn cách đó là $1+1+1+1+1+1$, $1+1+1+3$, $3+3$ và $1+1+4$.

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;
long long so_cach[1000005];         // so_cach[j] = số cách để được đúng j

int main() {
    int n, S;
    cin >> n >> S;
    so_cach[0] = 1;                 // số tiền 0: một cách, là không lấy tờ nào
    for (int i = 1; i <= n; i++) {
        int to_tien;
        cin >> to_tien;
        for (int j = to_tien; j <= S; j++) {
            so_cach[j] = (so_cach[j] + so_cach[j - to_tien]) % MOD;
        }
    }
    cout << so_cach[S];
    return 0;
}
```

Nếu đề tính $1 + 3$ và $3 + 1$ là hai cách khác nhau thì đổi chỗ hai vòng lặp: số tiền `j` ở vòng ngoài, loại tiền ở vòng trong. Đó chính là bài leo cầu thang ở trang [quy hoạch động](/wiki/quy-hoach-dong/).

## Có tạo được tổng S không

Cho $n$ số, hỏi có chọn ra được vài số có tổng đúng bằng $S$ không. Mỗi số dùng một lần nên vòng lặp lại đi giảm dần.

```text
Nhập:
4 11
3 34 4 7

In ra:
YES
```

```cpp
#include <bits/stdc++.h>
using namespace std;

bool tao_duoc[1000005];             // tao_duoc[j] = có tạo được tổng j không

int main() {
    int n, S;
    cin >> n >> S;
    tao_duoc[0] = true;             // không chọn số nào thì tổng bằng 0
    for (int i = 1; i <= n; i++) {
        int x;
        cin >> x;
        for (int j = S; j >= x; j--) {
            if (tao_duoc[j - x]) {
                tao_duoc[j] = true; // có tổng j - x rồi, thêm x thì được j
            }
        }
    }
    if (tao_duoc[S]) {
        cout << "YES";
    } else {
        cout << "NO";
    }
    return 0;
}
```

Muốn nhanh hơn khoảng 64 lần thì thay mảng `bool` bằng `bitset<1000005> tao_duoc;` và thay cả vòng lặp `j` bằng một dòng: `tao_duoc |= tao_duoc << x;`.

## Khi S quá lớn

Bảng có $S$ ô nên $S = 10^9$ là không thể. Xem lại giới hạn khác:

- Tổng giá trị nhỏ: đổi vai, ô thứ $v$ của bảng là khối lượng nhỏ nhất để đạt giá trị $v$.
- $n \le 40$: chia đồ làm hai nửa, liệt kê $2^{20}$ tập con mỗi nửa rồi ghép bằng [tìm kiếm nhị phân](/wiki/tim-kiem-nhi-phan/).
