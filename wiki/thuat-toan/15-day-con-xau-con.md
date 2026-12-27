---
title: Dãy con tăng dài nhất và xâu con chung
topic: Quy hoạch động
summary: Hai bài quy hoạch động kinh điển: LIS trong O(n log n), LCS và khoảng cách sửa xâu.
keywords: lis, lcs, longest increasing subsequence, longest common subsequence, edit distance, day con tang, palindrome
problems: xauconchun
---
Dãy con không cần liên tiếp, chỉ cần giữ thứ tự. Đoạn con (hay xâu con liên tiếp) thì phải liên tiếp. Đọc đề kỹ chỗ này trước khi làm.

## Dãy con tăng dài nhất, cách dễ hiểu

`dai[i]` là độ dài của dãy con tăng dài nhất **kết thúc tại** `a[i]`. Trước `a[i]` trong dãy con đó là một số `a[j]` nhỏ hơn, đứng bên trái. Thử mọi `j` rồi lấy cái dài nhất.

```text
Nhập:
8
3 1 4 1 5 9 2 6

In ra:
4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[5005];
int dai[5005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    int dap_an = 0;
    for (int i = 1; i <= n; i++) {
        dai[i] = 1;                              // ít nhất có chính a[i]
        for (int j = 1; j < i; j++) {
            if (a[j] < a[i]) {
                dai[i] = max(dai[i], dai[j] + 1);  // nối a[i] vào sau a[j]
            }
        }
        dap_an = max(dap_an, dai[i]);
    }
    cout << dap_an;
    return 0;
}
```

| `a[i]` | 3 | 1 | 4 | 1 | 5 | 9 | 2 | 6 |
|---|---|---|---|---|---|---|---|---|
| `dai[i]` | 1 | 1 | 2 | 1 | 3 | 4 | 2 | 4 |

Cách này mất $O(n^2)$, đủ cho $n \le 5000$.

## Dãy con tăng dài nhất, cách nhanh

Với mỗi độ dài, chỉ cần nhớ **số cuối nhỏ nhất** của một dãy con tăng dài như vậy, vì số cuối càng nhỏ thì càng dễ nối thêm. Khi đọc một số `x`:

- `x` lớn hơn mọi số cuối: nối được vào dãy dài nhất, có thêm một độ dài mới.
- Ngược lại: `x` thay cho số cuối đầu tiên lớn hơn hoặc bằng nó.

```text
Nhập:
8
3 1 4 1 5 9 2 6

In ra:
4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// so_cuoi[k] = số cuối nhỏ nhất của một dãy con tăng dài k
int so_cuoi[1000005];

int main() {
    int n;
    cin >> n;
    int dai_nhat = 0;           // độ dài lớn nhất tới lúc này
    for (int i = 1; i <= n; i++) {
        int x;
        cin >> x;

        // Vị trí đầu tiên có giá trị >= x, không có thì là dai_nhat + 1
        int k = lower_bound(so_cuoi + 1, so_cuoi + dai_nhat + 1, x) - so_cuoi;

        so_cuoi[k] = x;         // có một dãy con tăng dài k kết thúc ở x
        dai_nhat = max(dai_nhat, k);
    }
    cout << dai_nhat;
    return 0;
}
```

| Đọc `x` | `so_cuoi` sau đó |
|---|---|
| 3 | 3 |
| 1 | 1 |
| 4 | 1 4 |
| 1 | 1 4 |
| 5 | 1 4 5 |
| 9 | 1 4 5 9 |
| 2 | 1 2 5 9 |
| 6 | 1 2 5 6 |

- `so_cuoi` luôn tăng nên tìm bằng nhị phân được, tổng cộng $O(n \log n)$.
- Đáp số chỉ là **độ dài** `dai_nhat`. Các số trong `so_cuoi` không phải là dãy con cần tìm: ở ví dụ, 1 2 5 6 không phải là dãy con.
- Cần dãy **không giảm** thì đổi `lower_bound` thành `upper_bound`.

## Xâu con chung dài nhất

Cho hai xâu, tìm độ dài lớn nhất của một xâu có thể nhận được từ cả hai bằng cách xoá bớt ký tự.

`dai[i][j]` là đáp số cho `i` ký tự đầu của `a` và `j` ký tự đầu của `b`. Nhìn vào ký tự cuối của hai phần đó:

- Giống nhau: ghép chúng lại, được thêm $1$ so với `dai[i - 1][j - 1]`.
- Khác nhau: bỏ một trong hai ký tự, lấy cách nào tốt hơn.

```text
Nhập:
abcbdab
bdcaba

In ra:
4
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int dai[5005][5005];

int main() {
    string a, b;
    cin >> a >> b;
    int n = a.size(), m = b.size();

    // Hàng 0 và cột 0 bằng 0: một xâu rỗng thì không có gì chung
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            // Xâu đánh số từ 0 nên ký tự thứ i là a[i - 1]
            if (a[i - 1] == b[j - 1]) {
                dai[i][j] = dai[i - 1][j - 1] + 1;
            } else {
                dai[i][j] = max(dai[i - 1][j], dai[i][j - 1]);
            }
        }
    }
    cout << dai[n][m];
    return 0;
}
```

Một xâu chung dài nhất ở ví dụ là `bcba`. Hàng `i` chỉ cần hàng `i - 1`, nên khi hai xâu dài khoảng $10^4$ hãy giữ hai hàng thay cho cả bảng.

## Khoảng cách sửa xâu

Mỗi phép được thêm, xoá hoặc thay một ký tự. Cần ít nhất mấy phép để biến xâu `a` thành xâu `b`? Bảng giống hệt bài trên, chỉ khác cách tính.

```text
Nhập:
kitten
sitting

In ra:
3
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int so_phep[5005][5005];     // biến i ký tự đầu của a thành j ký tự đầu của b

int main() {
    string a, b;
    cin >> a >> b;
    int n = a.size(), m = b.size();

    for (int i = 0; i <= n; i++) {
        so_phep[i][0] = i;                       // xoá hết i ký tự
    }
    for (int j = 0; j <= m; j++) {
        so_phep[0][j] = j;                       // thêm đủ j ký tự
    }

    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            if (a[i - 1] == b[j - 1]) {      // giống nhau: không tốn phép nào
                so_phep[i][j] = so_phep[i - 1][j - 1];
            } else {
                int xoa = so_phep[i - 1][j] + 1;
                int them = so_phep[i][j - 1] + 1;
                int thay = so_phep[i - 1][j - 1] + 1;
                so_phep[i][j] = min(xoa, min(them, thay));
            }
        }
    }
    cout << so_phep[n][m];
    return 0;
}
```

## Những bài thật ra là xâu con chung

- Dãy con đối xứng dài nhất của một xâu: tìm xâu con chung của nó và chính nó viết ngược.
- Số ký tự ít nhất phải thêm để xâu thành đối xứng: độ dài của xâu trừ đi kết quả trên.
- Dãy con chung của hai hoán vị: đổi mỗi số của dãy thứ hai thành vị trí của nó trong dãy thứ nhất, rồi tìm dãy con tăng dài nhất. Nhờ vậy làm được với $n = 10^5$.
