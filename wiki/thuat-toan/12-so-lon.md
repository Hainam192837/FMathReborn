---
title: Tính toán với số lớn
topic: Số học
summary: Cộng, trừ, nhân, so sánh những số dài hàng nghìn chữ số trong C++.
keywords: bignum, big integer, so nguyen lon, xau so
---
`unsigned long long` chỉ chứa đến khoảng $1{,}8 \cdot 10^{19}$, tức 19 chữ số bất kỳ. Dài hơn thì lưu số dưới dạng xâu và tính như làm tay.

Được chọn ngôn ngữ thì **dùng Python**: số nguyên của Python dài bao nhiêu cũng được. Lưu ý `int(s)` và `print(x)` bị chặn ở 4300 chữ số từ Python 3.11, muốn dài hơn thì thêm `import sys; sys.set_int_max_str_digits(0)`.

## Cộng

```cpp
string add(string a, string b) {
    if (a.size() < b.size()) swap(a, b);
    b = string(a.size() - b.size(), '0') + b;  // thêm số 0 ở đầu cho bằng nhau
    int carry = 0;
    for (int i = (int)a.size() - 1; i >= 0; i--) {
        int digit = (a[i] - '0') + (b[i] - '0') + carry;
        a[i] = digit % 10 + '0';
        carry = digit / 10;
    }
    return carry ? "1" + a : a;
}
```

## So sánh và trừ

Hai số không âm, không có số $0$ thừa ở đầu: số nào dài hơn thì lớn hơn, dài bằng nhau thì so như so xâu.

```cpp
bool smaller(const string &a, const string &b) {
    if (a.size() != b.size()) return a.size() < b.size();
    return a < b;
}

string subtract(string a, string b) {  // cần a >= b
    b = string(a.size() - b.size(), '0') + b;
    int borrow = 0;
    for (int i = (int)a.size() - 1; i >= 0; i--) {
        int digit = a[i] - b[i] - borrow;
        borrow = digit < 0;
        a[i] = digit + (borrow ? 10 : 0) + '0';
    }
    size_t start = a.find_first_not_of('0');
    return start == string::npos ? "0" : a.substr(start);
}
```

Đừng quên xoá số $0$ ở đầu, nhưng phải để lại một chữ số khi kết quả bằng $0$.

## Nhân

Chữ số thứ $i$ nhân chữ số thứ $j$ (đếm từ phải, từ $0$) đóng góp vào vị trí $i + j$.

```cpp
string multiply(const string &a, const string &b) {
    int n = a.size(), m = b.size();
    vector<int> r(n + m);
    for (int i = n - 1; i >= 0; i--)
        for (int j = m - 1; j >= 0; j--) {
            int value = r[i + j + 1] + (a[i] - '0') * (b[j] - '0');
            r[i + j + 1] = value % 10;
            r[i + j] += value / 10;
        }
    string s;
    for (int x : r)
        if (!s.empty() || x) s += char(x + '0');
    return s.empty() ? "0" : s;
}
```

Mất $O(n \cdot m)$, đủ cho các số dài vài nghìn chữ số.

## Chia lấy dư cho một số nhỏ

Không cần số lớn, chỉ cần đi qua từng chữ số:

```cpp
long long mod(const string &a, long long m) {
    long long r = 0;
    for (char c : a) r = (r * 10 + (c - '0')) % m;
    return r;
}
```

Nhớ các dấu hiệu chia hết: cho $2, 5, 10$ xét chữ số cuối, cho $4$ xét hai chữ số cuối, cho $3$ và $9$ xét tổng các chữ số, cho $11$ xét hiệu giữa tổng các chữ số ở vị trí lẻ và vị trí chẵn.
