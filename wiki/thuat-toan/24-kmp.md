---
title: KMP và hàm Z
topic: Xâu ký tự
summary: Tìm mọi lần xuất hiện của một mẫu trong O(n + m), và tìm chu kỳ của xâu.
keywords: kmp, prefix function, z function, tim mau, chu ky, pattern matching
---
## Bảng "đầu khớp cuối"

Với mỗi vị trí $i$, ta cần `khop[i]`: xét phần xâu từ đầu đến vị trí $i$, có bao nhiêu ký tự **ở đầu** giống hệt ngần ấy ký tự **ở cuối**? Lấy số lớn nhất, không tính cả phần đó.

Ví dụ với xâu `abacaba`:

| Xét đến vị trí | Phần xâu | Đầu khớp cuối | `khop` |
|---|---|---|---|
| 0 | `a` | | 0 |
| 1 | `ab` | | 0 |
| 2 | `aba` | `a` | 1 |
| 3 | `abac` | | 0 |
| 4 | `abaca` | `a` | 1 |
| 5 | `abacab` | `ab` | 2 |
| 6 | `abacaba` | `aba` | 3 |

Tính `khop[i]` từ kết quả của vị trí trước: đang khớp `k` ký tự mà ký tự mới lại đúng bằng ký tự thứ `k` thì khớp được `k + 1`. Nếu không đúng thì thử phần khớp ngắn hơn, và phần đó đã tính sẵn ở `khop[k - 1]`.

```cpp
// khop[i] = số ký tự lớn nhất mà phần đầu của s khớp với phần kết thúc ở vị trí i
vector<int> tinh_khop(string s) {
    int n = s.size();
    vector<int> khop(n, 0);
    for (int i = 1; i < n; i++) {
        int k = khop[i - 1];        // vị trí trước đang khớp k ký tự
        while (k > 0 && s[i] != s[k]) {
            k = khop[k - 1];        // không nối được: thử phần khớp ngắn hơn
        }
        if (s[i] == s[k]) {
            k++;                    // nối được thêm ký tự này
        }
        khop[i] = k;
    }
    return khop;
}
```

## Tìm mọi lần xuất hiện của mẫu

Ghép lại thành một xâu: mẫu, rồi một ký tự không có trong cả hai xâu, rồi văn bản. Chỗ nào `khop` bằng độ dài của mẫu thì đúng một lần mẫu vừa kết thúc ở đó.

Dòng đầu là văn bản, dòng sau là mẫu. In các vị trí bắt đầu, đánh số từ $1$.

```text
Nhập:
abababa
aba

In ra:
1 3 5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> tinh_khop(string s) {
    int n = s.size();
    vector<int> khop(n, 0);
    for (int i = 1; i < n; i++) {
        int k = khop[i - 1];
        while (k > 0 && s[i] != s[k]) {
            k = khop[k - 1];
        }
        if (s[i] == s[k]) {
            k++;
        }
        khop[i] = k;
    }
    return khop;
}

int main() {
    string van_ban, mau;
    cin >> van_ban >> mau;
    int m = mau.size();

    string ghep = mau + "#" + van_ban;
    vector<int> khop = tinh_khop(ghep);

    for (int i = m + 1; i < (int)ghep.size(); i++) {
        if (khop[i] == m) {
            int ket_thuc = i - m;       // vị trí trong văn bản, đánh số từ 1
            cout << ket_thuc - m + 1 << " ";
        }
    }
    return 0;
}
```

Các lần xuất hiện đè lên nhau vẫn tìm đủ. Tổng cộng $O(n + m)$.

## Chu kỳ của xâu

Xâu `abcabcabc` là `abc` lặp lại ba lần. Muốn tìm đoạn lặp ngắn nhất thì nhìn ô cuối cùng của bảng `khop`: phần khớp dài $k$ nghĩa là xâu dời đi $n - k$ ký tự thì vẫn trùng với chính nó.

```text
Nhập:
abcabcabc

In ra:
abc
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> tinh_khop(string s) {
    int n = s.size();
    vector<int> khop(n, 0);
    for (int i = 1; i < n; i++) {
        int k = khop[i - 1];
        while (k > 0 && s[i] != s[k]) {
            k = khop[k - 1];
        }
        if (s[i] == s[k]) {
            k++;
        }
        khop[i] = k;
    }
    return khop;
}

int main() {
    string s;
    cin >> s;
    int n = s.size();
    vector<int> khop = tinh_khop(s);

    int do_dai = n - khop[n - 1];          // độ dài của đoạn lặp
    if (n % do_dai == 0) {
        cout << s.substr(0, do_dai);       // cả xâu là đoạn này lặp lại
    } else {
        cout << s;                         // không lặp: đoạn ngắn nhất là cả xâu
    }
    return 0;
}
```

## Hàm Z

`z[i]` là số ký tự khớp nhau khi so xâu `s` với phần của nó bắt đầu từ vị trí $i$. Nhiều người thấy cách này dễ nghĩ hơn. Với `abacaba` thì `z` là 0, 0, 1, 0, 3, 0, 1.

Để khỏi so lại từ đầu, ta nhớ đoạn khớp vươn xa nhất về bên phải. Vị trí $i$ nằm trong đoạn đó thì một phần kết quả đã biết sẵn.

```text
Nhập:
abacaba

In ra:
0 0 1 0 3 0 1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> tinh_z(string s) {
    int n = s.size();
    vector<int> z(n, 0);
    int trai = 0, phai = 0;          // đoạn khớp vươn xa nhất: từ trai đến phai - 1
    for (int i = 1; i < n; i++) {
        if (i < phai) {
            // Đoạn này giống phần đầu xâu, nên chép kết quả ở vị trí tương ứng
            z[i] = min(z[i - trai], phai - i);
        }
        // Thử khớp thêm từng ký tự
        while (i + z[i] < n && s[z[i]] == s[i + z[i]]) {
            z[i]++;
        }
        // Vươn xa hơn thì nhớ đoạn mới
        if (i + z[i] > phai) {
            trai = i;
            phai = i + z[i];
        }
    }
    return z;
}

int main() {
    string s;
    cin >> s;
    for (int x : tinh_z(s)) {
        cout << x << " ";
    }
    return 0;
}
```

Tìm mẫu bằng Z cũng ghép mẫu, ký tự `#` và văn bản. Chỗ nào `z[i]` bằng độ dài mẫu thì mẫu bắt đầu ở đó.

## Có cần không?

`van_ban.find(mau)` của C++ trong trường hợp xấu mất $O(n \cdot m)$, ví dụ tìm `aaa...ab` trong `aaa...a`. Hai xâu dài không quá $1000$ thì cứ dùng `find` cho nhanh. Lớn hơn thì dùng KMP.
