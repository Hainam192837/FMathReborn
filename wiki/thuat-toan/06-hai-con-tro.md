---
title: Hai con trỏ và cửa sổ trượt
topic: Dãy số
summary: Hai đầu của một đoạn chỉ tiến, không lùi, nên hai vòng lặp lồng nhau vẫn chỉ mất O(n).
keywords: two pointers, sliding window, cua so truot, doan con
problems: lolpointer memaikhobo dandenna26 vuonhoa123 bangthoama prob5lvc
---
Khi đề hỏi về **đoạn con liên tiếp** và đoạn dài thêm thì điều kiện chỉ thay đổi theo một chiều (ví dụ các số đều dương nên tổng chỉ tăng), hãy nghĩ tới hai con trỏ.

## Đoạn ngắn nhất có tổng ít nhất $S$

Các $a_i$ đều dương. Đầu phải $r$ đi từng bước. Đầu trái $l$ đuổi theo chừng nào đoạn vẫn còn đủ tổng.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    long long S;
    cin >> n >> S;
    vector<long long> a(n);
    for (auto &x : a) cin >> x;

    int best = n + 1, l = 0;
    long long sum = 0;
    for (int r = 0; r < n; r++) {
        sum += a[r];
        while (sum >= S) {
            best = min(best, r - l + 1);
            sum -= a[l++];
        }
    }
    cout << (best > n ? -1 : best);
}
```

Có vòng `while` trong vòng `for`, nhưng $l$ chỉ tăng và tăng nhiều nhất $n$ lần trong cả chương trình, nên tổng cộng là $O(n)$.

**Có số âm thì cách này sai**, vì thêm một số có thể làm tổng giảm. Khi đó dùng [mảng cộng dồn](/wiki/mang-cong-don/).

## Đoạn dài nhất có không quá $k$ giá trị khác nhau

Khuôn "dài nhất": thêm bên phải, hỏng thì bỏ bên trái cho tới khi hết hỏng, rồi ghi nhận.

```cpp
map<int, int> cnt;
int best = 0, l = 0;
for (int r = 0; r < n; r++) {
    cnt[a[r]]++;
    while ((int)cnt.size() > k) {
        if (--cnt[a[l]] == 0) cnt.erase(a[l]);
        l++;
    }
    best = max(best, r - l + 1);
}
```

Phải `erase` khi số lần về $0$, nếu không `cnt.size()` vẫn đếm cả giá trị đã biến mất.

## Đếm số đoạn thoả mãn

Nếu $[l, r]$ là đoạn dài nhất kết thúc ở $r$ mà vẫn thoả mãn, thì mọi đoạn ngắn hơn cũng kết thúc ở $r$ đều thoả mãn. Có $r - l + 1$ đoạn như vậy, chỉ cần cộng dồn `answer += r - l + 1` (dùng `long long`).

Cần đếm đoạn có **đúng** $k$ giá trị khác nhau thì lấy số đoạn "không quá $k$" trừ số đoạn "không quá $k - 1$".

## Cửa sổ độ dài cố định

```cpp
long long sum = 0, best = LLONG_MIN;
for (int i = 0; i < n; i++) {
    sum += a[i];
    if (i >= k) sum -= a[i - k];       // bỏ phần tử vừa ra khỏi cửa sổ
    if (i >= k - 1) best = max(best, sum);
}
```

## Hai con trỏ đi ngược chiều

Trên dãy đã sắp xếp, tìm hai số có tổng bằng $x$: một con trỏ ở đầu, một ở cuối. Tổng nhỏ quá thì đẩy con trỏ trái lên, lớn quá thì kéo con trỏ phải xuống.
