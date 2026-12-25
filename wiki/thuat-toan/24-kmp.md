---
title: KMP và hàm Z
topic: Xâu ký tự
summary: Tìm mọi lần xuất hiện của một mẫu trong O(n + m), và tìm chu kỳ của xâu.
keywords: kmp, prefix function, z function, tim mau, chu ky, pattern matching
---
## Hàm tiền tố

`pi[i]` là độ dài lớn nhất của một phần đầu của $s$ mà cũng là phần cuối của $s_0 s_1 \dots s_i$ (không tính cả đoạn).

Ví dụ $s$ = `abacaba` thì `pi` = $0, 0, 1, 0, 1, 2, 3$.

```cpp
vector<int> prefix_function(const string &s) {
    int n = s.size();
    vector<int> pi(n);
    for (int i = 1; i < n; i++) {
        int k = pi[i - 1];
        while (k > 0 && s[i] != s[k]) k = pi[k - 1];
        if (s[i] == s[k]) k++;
        pi[i] = k;
    }
    return pi;
}
```

Ý chính nằm ở vòng `while`: so hỏng thì không bắt đầu lại từ đầu, mà lùi về phần đầu ngắn hơn vẫn còn khớp.

## Tìm mẫu

Ghép mẫu, một ký tự không có trong cả hai xâu, rồi tới văn bản. Chỗ nào `pi` bằng độ dài của mẫu là một lần xuất hiện.

```cpp
vector<int> find_all(const string &text, const string &pattern) {
    int m = pattern.size();
    vector<int> pi = prefix_function(pattern + '#' + text), result;
    for (int i = m + 1; i < (int)pi.size(); i++)
        if (pi[i] == m) result.push_back(i - 2 * m);  // vị trí bắt đầu trong text
    return result;
}
```

Các lần xuất hiện có thể đè lên nhau, và hàm này tìm đủ.

## Chu kỳ của xâu

Gọi $k$ là phần tử cuối của `pi`. Chu kỳ ngắn nhất của xâu là $n - k$. Nếu $n$ chia hết cho $n - k$ thì xâu là một đoạn dài $n - k$ lặp lại nguyên lần. Ví dụ `abcabcabc` có $n = 9$, $k = 6$, nên đoạn lặp dài $3$.

## Hàm Z

`z[i]` là độ dài đoạn chung dài nhất của $s$ và phần của $s$ bắt đầu từ $i$. Giải được các bài giống KMP, và nhiều người thấy dễ nghĩ hơn.

```cpp
vector<int> z_function(const string &s) {
    int n = s.size();
    vector<int> z(n);
    for (int i = 1, l = 0, r = 0; i < n; i++) {
        if (i < r) z[i] = min(r - i, z[i - l]);
        while (i + z[i] < n && s[z[i]] == s[i + z[i]]) z[i]++;
        if (i + z[i] > r) {
            l = i;
            r = i + z[i];
        }
    }
    return z;
}
```

Tìm mẫu bằng Z cũng ghép `mẫu + '#' + văn bản`, và chỗ nào `z[i]` bằng độ dài mẫu là một lần xuất hiện.

## Có cần không?

`text.find(pattern)` của C++ trong trường hợp xấu mất $O(n \cdot m)$, ví dụ tìm `aaa...ab` trong `aaa...a`. Với $n, m \le 1000$ thì cứ dùng `find` cho nhanh. Lớn hơn thì dùng KMP.
