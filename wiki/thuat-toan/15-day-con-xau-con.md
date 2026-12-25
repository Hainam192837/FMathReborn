---
title: Dãy con tăng dài nhất và xâu con chung
topic: Quy hoạch động
summary: Hai bài quy hoạch động kinh điển: LIS trong O(n log n), LCS và khoảng cách sửa xâu.
keywords: lis, lcs, longest increasing subsequence, longest common subsequence, edit distance, day con tang, palindrome
problems: xauconchun
---
Dãy con không cần liên tiếp, chỉ cần giữ thứ tự. Đoạn con (hay xâu con liên tiếp) thì phải liên tiếp. Đọc đề kỹ chỗ này trước khi làm.

## Dãy con tăng dài nhất, $O(n^2)$

$d_i$ là độ dài dãy con tăng dài nhất **kết thúc tại** $a_i$. Phần tử đứng ngay trước là một $a_j$ nhỏ hơn, với $j < i$.

```cpp
int best = 0;
for (int i = 0; i < n; i++) {
    d[i] = 1;
    for (int j = 0; j < i; j++)
        if (a[j] < a[i]) d[i] = max(d[i], d[j] + 1);
    best = max(best, d[i]);
}
```

## Dãy con tăng dài nhất, $O(n \log n)$

Giữ mảng `tail`: `tail[k]` là phần tử cuối nhỏ nhất của một dãy con tăng dài $k + 1$. Mảng này luôn tăng nên tìm chỗ bằng nhị phân được.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<int> tail;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        auto it = lower_bound(tail.begin(), tail.end(), x);
        if (it == tail.end()) tail.push_back(x);
        else *it = x;
    }
    cout << tail.size();
}
```

- Cần dãy **không giảm** thì đổi `lower_bound` thành `upper_bound`.
- `tail` chỉ có độ dài đúng. Các số trong đó **không** phải là dãy con cần tìm.

## Xâu con chung dài nhất

$d_{i,j}$ là đáp số cho $i$ ký tự đầu của $a$ và $j$ ký tự đầu của $b$.

```cpp
int lcs(const string &a, const string &b) {
    int n = a.size(), m = b.size();
    vector<vector<int>> d(n + 1, vector<int>(m + 1));
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= m; j++)
            if (a[i - 1] == b[j - 1]) d[i][j] = d[i - 1][j - 1] + 1;
            else d[i][j] = max(d[i - 1][j], d[i][j - 1]);
    return d[n][m];
}
```

Hàng $i$ chỉ cần hàng $i - 1$, nên khi $n, m$ khoảng $10^4$ hãy giữ hai hàng thay cho cả bảng.

## Khoảng cách sửa xâu

Số phép thêm, xoá, thay ký tự ít nhất để biến $a$ thành $b$. Bảng giống hệt, chỉ khác công thức:

- Hai ký tự giống nhau: $d_{i,j} = d_{i-1,j-1}$.
- Khác nhau: $d_{i,j} = 1 + \min(d_{i-1,j},\ d_{i,j-1},\ d_{i-1,j-1})$, lần lượt là xoá, thêm, thay.
- Cơ sở: $d_{i,0} = i$ và $d_{0,j} = j$.

## Những bài thật ra là LCS

- Dãy con đối xứng dài nhất của $s$: LCS của $s$ và $s$ viết ngược.
- Số ký tự ít nhất phải thêm để $s$ thành đối xứng: độ dài của $s$ trừ đi kết quả trên.
- LCS của hai hoán vị: đổi mỗi số của dãy thứ hai thành vị trí của nó trong dãy thứ nhất, rồi tìm dãy con tăng dài nhất. Nhờ vậy làm được với $n = 10^5$.
