---
title: Tính toán với số lớn
topic: Số học
summary: Cộng, trừ, nhân, so sánh những số dài hàng nghìn chữ số trong C++.
keywords: bignum, big integer, so nguyen lon, xau so
---
`unsigned long long` chỉ chứa đến khoảng $1{,}8 \cdot 10^{19}$, tức 19 chữ số bất kỳ. Dài hơn thì lưu số dưới dạng xâu và tính như đặt tính trên giấy.

Được chọn ngôn ngữ thì **dùng Python**: số nguyên của Python dài bao nhiêu cũng được. Lưu ý `int(s)` và `print(x)` bị chặn ở 4300 chữ số từ Python 3.11, muốn dài hơn thì thêm `import sys; sys.set_int_max_str_digits(0)`.

Hai điều cần nhớ khi làm việc với ký tự: `'7' - '0'` cho ra số `7`, và `char(7 + '0')` cho ra ký tự `'7'`.

## Cộng

Thêm các số $0$ vào trước số ngắn hơn cho hai số dài bằng nhau, rồi cộng từ phải sang trái và nhớ.

```text
Nhập:
99999999999999999999 1

In ra:
100000000000000000000
```

```cpp
#include <bits/stdc++.h>
using namespace std;

string cong(string a, string b) {
    // Thêm số 0 vào đầu cho hai số dài bằng nhau
    int n = max(a.size(), b.size());
    a = string(n - a.size(), '0') + a;
    b = string(n - b.size(), '0') + b;

    string ket_qua = a;                    // chỉ để có đủ n chữ số, sẽ ghi đè
    int nho = 0;
    for (int i = n - 1; i >= 0; i--) {     // cộng từ hàng đơn vị
        int tong = (a[i] - '0') + (b[i] - '0') + nho;
        ket_qua[i] = char(tong % 10 + '0');
        nho = tong / 10;
    }
    if (nho > 0) {
        ket_qua = "1" + ket_qua;
    }
    return ket_qua;
}

int main() {
    string a, b;
    cin >> a >> b;
    cout << cong(a, b);
    return 0;
}
```

`string(5, '0')` là một xâu gồm 5 ký tự `0`.

## So sánh và trừ

Hai số không âm, không có số $0$ thừa ở đầu: số nào dài hơn thì lớn hơn, dài bằng nhau thì so như so xâu. Khi trừ thì lấy số lớn trừ số nhỏ, nếu bị đổi chỗ thì thêm dấu trừ.

```text
Nhập:
1000 1234

In ra:
-234
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// a có nhỏ hơn b không?
bool nho_hon(string a, string b) {
    if (a.size() != b.size()) {
        return a.size() < b.size();        // ít chữ số hơn thì nhỏ hơn
    }
    return a < b;                          // cùng số chữ số thì so như so xâu
}

// Tính a - b, cần a >= b
string tru(string a, string b) {
    int n = a.size();
    b = string(n - b.size(), '0') + b;     // cho hai số dài bằng nhau

    string ket_qua = a;
    int muon = 0;                          // hàng trước có mượn 1 không
    for (int i = n - 1; i >= 0; i--) {
        int hieu = (a[i] - '0') - (b[i] - '0') - muon;
        if (hieu < 0) {                    // không đủ trừ: mượn 1 ở hàng bên trái
            hieu += 10;
            muon = 1;
        } else {
            muon = 0;
        }
        ket_qua[i] = char(hieu + '0');
    }

    // Bỏ các số 0 thừa ở đầu, nhưng giữ lại ít nhất một chữ số
    int dau = 0;
    while (dau < n - 1 && ket_qua[dau] == '0') {
        dau++;
    }
    return ket_qua.substr(dau);
}

int main() {
    string a, b;
    cin >> a >> b;
    if (nho_hon(a, b)) {
        cout << "-" << tru(b, a);
    } else {
        cout << tru(a, b);
    }
    return 0;
}
```

## Nhân

Đánh số các hàng từ phải sang trái, hàng đơn vị là hàng $0$. Hàng $i$ của số này nhân hàng $j$ của số kia thì cộng vào hàng $i + j$ của kết quả, giống như $20 \cdot 300 = 6000$: hàng $1$ nhân hàng $2$ ra hàng $3$.

```text
Nhập:
123456789 987654321

In ra:
121932631112635269
```

```cpp
#include <bits/stdc++.h>
using namespace std;

string nhan(string a, string b) {
    int n = a.size(), m = b.size();

    // Đảo ngược để chữ số hàng đơn vị nằm ở vị trí 0
    reverse(a.begin(), a.end());
    reverse(b.begin(), b.end());

    // Bước 1: nhân từng cặp chữ số, chưa cần nhớ
    vector<int> hang(n + m, 0);
    for (int i = 0; i < n; i++) {
        for (int j = 0; j < m; j++) {
            hang[i + j] += (a[i] - '0') * (b[j] - '0');
        }
    }

    // Bước 2: mỗi hàng chỉ giữ một chữ số, phần thừa nhớ sang hàng kế tiếp
    for (int i = 0; i < n + m - 1; i++) {
        hang[i + 1] += hang[i] / 10;
        hang[i] = hang[i] % 10;
    }

    // Bước 3: bỏ các số 0 thừa, rồi viết từ hàng cao xuống hàng đơn vị
    int cao_nhat = n + m - 1;
    while (cao_nhat > 0 && hang[cao_nhat] == 0) {
        cao_nhat--;
    }
    string ket_qua = "";
    for (int i = cao_nhat; i >= 0; i--) {
        ket_qua += char(hang[i] + '0');
    }
    return ket_qua;
}

int main() {
    string a, b;
    cin >> a >> b;
    cout << nhan(a, b);
    return 0;
}
```

Mất $O(n \cdot m)$, đủ cho các số dài vài nghìn chữ số.

## Chia lấy dư cho một số nhỏ

Không cần số lớn. Đọc từng chữ số từ trái sang: thêm một chữ số vào cuối nghĩa là nhân $10$ rồi cộng chữ số đó.

```text
Nhập:
123456789012345678901234567890 97

In ra:
52
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    string a;
    long long m;
    cin >> a >> m;

    long long du = 0;
    for (char c : a) {
        int chu_so = c - '0';
        du = (du * 10 + chu_so) % m;
    }
    cout << du;
    return 0;
}
```

Nhớ các dấu hiệu chia hết: cho $2, 5, 10$ xét chữ số cuối, cho $4$ xét hai chữ số cuối, cho $3$ và $9$ xét tổng các chữ số, cho $11$ xét hiệu giữa tổng các chữ số ở vị trí lẻ và vị trí chẵn. Bảng đầy đủ ở trang [chữ số và dấu hiệu chia hết](/wiki/chu-so-va-chia-het/).
