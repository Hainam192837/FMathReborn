---
title: Đọc ghi nhanh và làm việc với file
topic: Khi viết code
summary: Hai dòng để cin nhanh như scanf, freopen cho bài kiểu Themis, và những kiểu dữ liệu vào hay làm hỏng bài.
keywords: freopen, themis, fast io, sync_with_stdio, getline, file inp out, scanf, endl
problems: xaudaquy
---
## Đọc nhanh trong C++

```cpp
ios::sync_with_stdio(false);
cin.tie(nullptr);
```

Đặt hai dòng này ở đầu `main`. Với $10^6$ số, chúng giảm thời gian đọc đi vài lần. Có hai điều phải nhớ:

- Đã bật thì không trộn `cin` với `scanf`, hoặc `cout` với `printf`. Thứ tự đọc và in sẽ loạn.
- Xuống dòng bằng `'\n'`, đừng dùng `endl`. `endl` ép ghi ra ngay mỗi lần, in $10^5$ dòng là thấy chậm rõ.

## Đọc nhanh trong Python

```python
import sys
input = sys.stdin.readline

n = int(input())
a = list(map(int, input().split()))
print("\n".join(map(str, a)))
```

Gom kết quả vào một danh sách rồi in một lần, nhanh hơn gọi `print` hàng nghìn lần. Khi đọc xâu bằng `readline`, nhớ `.strip()` vì ký tự xuống dòng vẫn dính ở cuối.

## Bài đọc ghi bằng file

Nhiều đề thi học sinh giỏi yêu cầu đọc từ `BAI1.INP` và ghi ra `BAI1.OUT`. Trong C++:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    if (fopen("BAI1.INP", "r")) {
        freopen("BAI1.INP", "r", stdin);
        freopen("BAI1.OUT", "w", stdout);
    }
    int a, b;
    cin >> a >> b;
    cout << a + b;
}
```

Dòng `if` giúp chạy được ở cả hai nơi: có file thì đọc file, không có thì đọc bàn phím.

Trên FMath, hãy nhìn đề: đề ghi tên file thì dùng file, không ghi thì đọc và in bình thường. Sai tên file là mất cả bài, nên chép tên từ đề chứ đừng gõ lại. Muốn chạy giống máy chấm Themis thì chọn ngôn ngữ **C++ Themis** khi nộp.

## Đọc cả dòng có dấu cách

`cin >> s` dừng ở dấu cách. Đọc cả dòng thì dùng `getline`, và chú ý khi nó đứng sau `cin >>`:

```cpp
int n;
string line;
cin >> n;
cin.ignore(numeric_limits<streamsize>::max(), '\n');  // bỏ phần còn lại của dòng chứa n
getline(cin, line);
```

Thiếu dòng `ignore` thì `getline` đọc được một dòng rỗng.

File tạo trên Windows kết thúc dòng bằng hai ký tự `\r\n`. Đọc bằng `getline` trên Linux thì còn dư `\r` ở cuối, làm so sánh xâu sai mà nhìn không ra:

```cpp
if (!line.empty() && line.back() == '\r') line.pop_back();
```

## Đọc đến hết dữ liệu

```cpp
long long x, sum = 0;
while (cin >> x) sum += x;
```

## In số thực

```cpp
cout << fixed << setprecision(6) << value << '\n';
```

Không có `fixed` thì `cout` chỉ in 6 chữ số có nghĩa, và số lớn sẽ thành dạng `1.23457e+06`.
