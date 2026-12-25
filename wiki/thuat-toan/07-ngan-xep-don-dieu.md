---
title: Ngăn xếp và hàng đợi đơn điệu
topic: Dãy số
summary: Tìm phần tử lớn hơn gần nhất, và giá trị nhỏ nhất của mọi cửa sổ, đều trong O(n).
keywords: monotonic stack, deque, stack, sliding window minimum, phan tu lon hon gan nhat, histogram
problems: diuongbia1
---
Ý tưởng chung: bỏ ngay những phần tử chắc chắn không bao giờ dùng tới nữa. Những gì còn lại tự nhiên có thứ tự.

## Phần tử lớn hơn gần nhất bên phải

Giữ trong ngăn xếp các vị trí **chưa tìm được** đáp án. Khi gặp $a_i$, mọi vị trí ở đỉnh có giá trị nhỏ hơn $a_i$ đều nhận $i$ làm đáp án.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<int> a(n), answer(n, -1), st;
    for (auto &x : a) cin >> x;
    for (int i = 0; i < n; i++) {
        while (!st.empty() && a[st.back()] < a[i]) {
            answer[st.back()] = a[i];
            st.pop_back();
        }
        st.push_back(i);
    }
    for (int x : answer) cout << x << ' ';
}
```

Mỗi vị trí vào ngăn xếp một lần và ra nhiều nhất một lần, nên tổng là $O(n)$.

Muốn tìm bên trái thì cũng vòng lặp đó: ngay trước khi `push_back(i)`, đỉnh ngăn xếp chính là phần tử lớn hơn hoặc bằng gần nhất bên trái của $i$.

## Hình chữ nhật lớn nhất trong biểu đồ cột

Với mỗi cột, hình chữ nhật cao đúng bằng cột đó kéo sang hai bên cho tới khi gặp cột thấp hơn. Thêm một cột cao $0$ ở cuối để mọi cột đều được tính.

```cpp
long long largest(vector<int> h) {
    h.push_back(0);
    vector<int> st;
    long long best = 0;
    for (int i = 0; i < (int)h.size(); i++) {
        while (!st.empty() && h[st.back()] >= h[i]) {
            long long height = h[st.back()];
            st.pop_back();
            int left = st.empty() ? 0 : st.back() + 1;
            best = max(best, height * (i - left));
        }
        st.push_back(i);
    }
    return best;
}
```

## Giá trị nhỏ nhất của mọi cửa sổ dài $k$

Lần này cần bỏ cả ở đầu (phần tử đã ra khỏi cửa sổ) nên dùng `deque`.

```cpp
deque<int> q;  // các vị trí, giá trị tăng dần từ đầu đến cuối
for (int i = 0; i < n; i++) {
    while (!q.empty() && a[q.back()] >= a[i]) q.pop_back();
    q.push_back(i);
    if (q.front() <= i - k) q.pop_front();
    if (i >= k - 1) cout << a[q.front()] << ' ';
}
```

Vì sao bỏ được phần tử ở cuối khi nó lớn hơn hoặc bằng $a_i$? Vì $a_i$ vừa nhỏ hơn hoặc bằng, vừa ở lại cửa sổ lâu hơn. Phần tử kia không còn cơ hội làm nhỏ nhất.
