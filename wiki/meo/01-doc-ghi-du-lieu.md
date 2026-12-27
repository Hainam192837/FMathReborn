---
title: Đọc ghi nhanh và làm việc với file
topic: Khi viết code
summary: Hai dòng để cin nhanh như scanf, freopen cho bài kiểu Themis, và những kiểu dữ liệu vào hay làm hỏng bài.
keywords: freopen, themis, fast io, sync_with_stdio, getline, file inp out, scanf, endl
problems: xaudaquy
---
## Đọc nhanh trong C++

Đặt hai dòng này ở đầu `main`, chúng giúp `cin` và `cout` chạy nhanh hơn vài lần khi có hàng trăm nghìn số:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    long long tong = 0;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        tong += x;
    }
    cout << tong << "\n";
    return 0;
}
```

Có hai điều phải nhớ:

- Đã dùng hai dòng này thì không trộn `cin` với `scanf`, hoặc `cout` với `printf`. Thứ tự đọc và in sẽ loạn.
- Xuống dòng bằng `"\n"`, đừng dùng `endl`. `endl` ép ghi ra ngay mỗi lần, in $10^5$ dòng là thấy chậm rõ.

## Đọc nhanh trong Python

```python
import sys

input = sys.stdin.readline           # từ giờ input() đọc nhanh hơn

n = int(input())
a = list(map(int, input().split()))  # đọc cả dòng thành danh sách số

ket_qua = []
for x in a:
    ket_qua.append(str(x * 2))
print("\n".join(ket_qua))            # gom lại, in một lần
```

In một lần nhanh hơn gọi `print` hàng nghìn lần. Khi đọc xâu theo cách này, viết `input().strip()` vì ký tự xuống dòng vẫn dính ở cuối.

## Bài đọc ghi bằng file

Nhiều đề thi học sinh giỏi yêu cầu đọc từ `BAI1.INP` và ghi ra `BAI1.OUT`. Chỉ cần thêm hai dòng `freopen`, phần còn lại vẫn dùng `cin` và `cout` như thường:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    freopen("BAI1.INP", "r", stdin);     // cin sẽ đọc từ file này
    freopen("BAI1.OUT", "w", stdout);    // cout sẽ ghi vào file này

    int a, b;
    cin >> a >> b;
    cout << a + b;
    return 0;
}
```

Muốn chạy được cả khi không có file (để gõ thử từ bàn phím) thì kiểm tra file có tồn tại không:

```cpp
if (fopen("BAI1.INP", "r") != NULL) {    // mở được, nghĩa là có file
    freopen("BAI1.INP", "r", stdin);
    freopen("BAI1.OUT", "w", stdout);
}
```

Trên FMath, hãy nhìn đề: đề ghi tên file thì dùng file, không ghi thì đọc và in bình thường. Sai tên file là mất cả bài, nên chép tên từ đề chứ đừng gõ lại. Muốn chạy giống máy chấm Themis thì chọn ngôn ngữ **C++ Themis** khi nộp.

## Đọc cả dòng có dấu cách

`cin >> s` dừng ở dấu cách. Đọc cả dòng thì dùng `getline`. Khi nó đứng sau `cin >>` thì phải bỏ phần còn lại của dòng trước, nếu không `getline` đọc được một dòng rỗng:

```text
Nhập:
12
Nguyen Van An

In ra:
12 tuoi: Nguyen Van An
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int tuoi;
    string ho_ten;
    cin >> tuoi;
    cin.ignore(1000, '\n');        // bỏ qua tới hết dòng chứa số tuổi
    getline(cin, ho_ten);          // rồi mới đọc cả dòng họ tên
    cout << tuoi << " tuoi: " << ho_ten;
    return 0;
}
```

File tạo trên Windows kết thúc dòng bằng hai ký tự `\r\n`. Đọc bằng `getline` trên Linux thì còn dư `\r` ở cuối, làm so sánh xâu sai mà nhìn không ra. Bỏ nó đi như sau:

```cpp
if (!dong.empty() && dong.back() == '\r') {
    dong.pop_back();
}
```

## Đọc đến hết dữ liệu

Đề không cho biết có bao nhiêu số thì đặt `cin` vào điều kiện của `while`. Hết dữ liệu thì vòng lặp tự dừng.

```text
Nhập:
5 10 20

In ra:
35
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    long long x;
    long long tong = 0;
    while (cin >> x) {         // còn đọc được thì còn chạy
        tong += x;
    }
    cout << tong;
    return 0;
}
```

## In số thực

```cpp
double x = 1234567.891;
cout << x << "\n";                                // 1.23457e+06
cout << fixed << setprecision(2) << x << "\n";    // 1234567.89
```

`fixed` để in dạng bình thường, `setprecision(2)` để lấy 2 chữ số sau dấu phẩy. Chỉ cần viết một lần, các số thực in sau đó đều theo kiểu này.
