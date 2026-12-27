---
title: Xâu và ký tự trong C++
topic: C++
summary: Cắt, tìm, thay, đổi số sang xâu, tách từ, và các phép với mã ASCII.
keywords: string, substr, find, stoi, to_string, stringstream, getline, toupper, isdigit, ascii
problems: xaudaquy heartbroke probl5lvlb
---
## Thao tác thường dùng

Xâu đánh số từ $0$. Với `s = "hello"`:

| Viết | Kết quả |
|---|---|
| `s.size()` | `5` |
| `s[1]` | `'e'` |
| `s.substr(1, 3)` | `"ell"`: từ vị trí 1, lấy **3 ký tự** |
| `s.substr(2)` | `"llo"`: từ vị trí 2 đến hết |
| `s.find("lo")` | `3`: vị trí xuất hiện đầu tiên |
| `s.rfind('l')` | `3`: vị trí xuất hiện cuối cùng |
| `s.insert(1, "--")` | `"h--ello"` |
| `s.erase(1, 2)` | `"hlo"`: từ vị trí 1, xoá 2 ký tự |
| `s.replace(0, 1, "J")` | `"Jello"` |

Tham số thứ hai của `substr` là **số ký tự**, không phải vị trí cuối. Muốn lấy đoạn từ `dau` đến `cuoi` thì viết `s.substr(dau, cuoi - dau + 1)`.

Không tìm thấy thì `find` trả về một giá trị đặc biệt tên là `string::npos`. Đừng so với `-1`:

```cpp
if (s.find("lo") != string::npos) {
    cout << "co";
} else {
    cout << "khong co";
}
```

## Đếm số lần xuất hiện

Đếm xem xâu `mau` xuất hiện mấy lần trong xâu `s`, tính cả các lần đè lên nhau:

```text
Nhập:
banana ana

In ra:
2
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    string s, mau;
    cin >> s >> mau;

    int so_lan = 0;
    size_t vi_tri = s.find(mau);              // lần xuất hiện đầu tiên
    while (vi_tri != string::npos) {          // còn tìm thấy thì còn đếm
        so_lan++;
        vi_tri = s.find(mau, vi_tri + 1);     // tìm tiếp từ ngay sau vị trí vừa rồi
    }
    cout << so_lan;
    return 0;
}
```

`size_t` là kiểu số không âm mà `find` trả về. Xâu dài thì dùng [KMP](/wiki/kmp/).

## Đổi qua lại giữa số và xâu

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int a = stoi("123");                      // xâu thành int
    long long b = stoll("123456789012");      // xâu thành long long
    double c = stod("3.14");                  // xâu thành số thực
    string d = to_string(456);                // số thành xâu "456"

    cout << a + 1 << "\n";                    // 124
    cout << b + 1 << "\n";                    // 123456789013
    cout << c * 2 << "\n";                    // 6.28
    cout << d + "7" << "\n";                  // 4567: nối hai xâu

    cout << stoi("1011", nullptr, 2) << "\n";      // 11: đọc xâu theo hệ nhị phân
    cout << bitset<8>(11).to_string() << "\n";     // 00001011: 11 ở hệ nhị phân
    return 0;
}
```

`stoi` làm chương trình chết nếu xâu không bắt đầu bằng số, hoặc số quá lớn.

## Ký tự là số

Mỗi ký tự có một mã số, các chữ cái liền nhau thì mã liền nhau. Vì vậy trừ hai ký tự cho nhau là biết chúng cách nhau bao nhiêu:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    char c = '7';
    int chu_so = c - '0';                     // ký tự '7' thành số 7
    cout << chu_so + 1 << "\n";               // 8

    char chu = 'd';
    int thu_tu = chu - 'a';                   // 'a' là 0, 'b' là 1, ..., 'd' là 3
    cout << thu_tu << "\n";                   // 3

    // Dịch đi 3 chữ cái, quá 'z' thì quay lại 'a'
    char moi = char((thu_tu + 3) % 26 + 'a');
    cout << moi << "\n";                      // g
    return 0;
}
```

| Hàm | Kiểm tra hoặc đổi |
|---|---|
| `isdigit(c)` | Có phải chữ số không |
| `isalpha(c)` | Có phải chữ cái không |
| `isalnum(c)` | Có phải chữ cái hoặc chữ số không |
| `isupper(c)`, `islower(c)` | Có phải chữ hoa, chữ thường không |
| `toupper(c)`, `tolower(c)` | Đổi thành chữ hoa, chữ thường |

`toupper` trả về một con số. Viết `cout << toupper(c)` sẽ in ra mã, hãy viết `cout << (char)toupper(c)`. Đổi cả xâu sang chữ thường:

```cpp
for (int i = 0; i < (int)s.size(); i++) {
    s[i] = tolower(s[i]);
}
```

## Tách từ

`stringstream` cho phép đọc từ một xâu giống như đọc từ `cin`:

```text
Nhập:
  hoc   sinh gioi

In ra:
3
hoc
sinh
gioi
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    string dong;
    getline(cin, dong);                  // đọc cả dòng, gồm cả dấu cách

    stringstream ss(dong);
    vector<string> cac_tu;
    string tu;
    while (ss >> tu) {                   // tự bỏ qua các dấu cách thừa
        cac_tu.push_back(tu);
    }

    cout << cac_tu.size() << "\n";
    for (string t : cac_tu) {
        cout << t << "\n";
    }
    return 0;
}
```

Tách theo dấu phẩy thì thay `ss >> tu` bằng `getline(ss, tu, ',')`.

## Đếm chữ cái

```text
Nhập:
banana

In ra:
a 3
b 1
n 2
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    string s;
    cin >> s;                            // xâu chỉ gồm chữ thường
    int so_lan[26] = {0};                // ô 0 cho 'a', ô 1 cho 'b', ...
    for (char c : s) {
        so_lan[c - 'a']++;
    }
    for (int i = 0; i < 26; i++) {
        if (so_lan[i] > 0) {
            cout << char(i + 'a') << " " << so_lan[i] << "\n";
        }
    }
    return 0;
}
```

## Kiểm tra đối xứng

Viết ngược lại mà vẫn như cũ thì xâu đối xứng:

```cpp
string nguoc = s;
reverse(nguoc.begin(), nguoc.end());
if (s == nguoc) {
    cout << "doi xung";
}
```

## So sánh và nối

- So sánh `<` giữa hai xâu theo thứ tự từ điển: `"abc" < "abd"`, và `"10" < "9"`. Muốn so như số thì so độ dài trước, xem [số lớn](/wiki/so-lon/).
- Hai xâu là đảo chữ của nhau khi sắp xếp xong thì bằng nhau.
- `s += c` rất nhanh. `s = s + c` chép lại cả xâu, lặp $10^5$ lần là quá chậm.
- Thêm vào **đầu** xâu cũng chậm như vậy: hãy thêm vào cuối, rồi `reverse` một lần.
