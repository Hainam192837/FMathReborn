---
title: Sinh test và đối chiếu với bản trâu
topic: Tìm lỗi
summary: Cho máy tự tìm test làm bài của bạn sai, thay vì ngồi nhìn code.
keywords: stress test, brute force, trau, so sanh, sinh test, random, doi chieu
---
Bài bị WA mà không biết sai ở đâu? Viết thêm một bản chậm nhưng chắc chắn đúng, rồi cho hai bản chạy trên hàng nghìn test nhỏ ngẫu nhiên. Test đầu tiên hai bản khác nhau chính là thứ bạn cần.

## Cần ba chương trình

Lấy ví dụ bài: cho $n$ số, tìm tổng lớn nhất của một đoạn liên tiếp (ít nhất một số).

**`bai.cpp`** là bài của bạn, cần nhanh:

```text
Nhập:
6
4 -1 2 -7 5 3

In ra:
8
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    long long ket_thuc_o_day = 0;    // tổng lớn nhất của đoạn kết thúc ở số vừa đọc
    long long dap_an = 0;
    for (int i = 1; i <= n; i++) {
        long long x;
        cin >> x;
        ket_thuc_o_day = max(ket_thuc_o_day + x, x);
        dap_an = max(dap_an, ket_thuc_o_day);
    }
    cout << dap_an;
    return 0;
}
```

**`trau.cpp`** thử mọi đoạn. Không cần nhanh, chỉ cần đơn giản tới mức không thể sai:

```text
Nhập:
6
4 -1 2 -7 5 3

In ra:
8
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int a[1005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }
    int dap_an = a[1];
    for (int dau = 1; dau <= n; dau++) {
        int tong = 0;
        for (int cuoi = dau; cuoi <= n; cuoi++) {
            tong += a[cuoi];
            dap_an = max(dap_an, tong);
        }
    }
    cout << dap_an;
    return 0;
}
```

**`sinh.cpp`** tạo một test ngẫu nhiên. Nó nhận một số từ dòng lệnh, cùng một số thì luôn ra cùng một test:

```cpp
#include <bits/stdc++.h>
using namespace std;

// Một số ngẫu nhiên từ nho đến lon
int ngau_nhien(int nho, int lon) {
    return nho + rand() % (lon - nho + 1);
}

int main(int argc, char *argv[]) {
    srand(atoi(argv[1]));                // argv[1] là số nhận từ dòng lệnh

    int n = ngau_nhien(1, 6);
    cout << n << "\n";
    for (int i = 1; i <= n; i++) {
        cout << ngau_nhien(-5, 5) << " ";
    }
    return 0;
}
```

Dùng số **nhỏ**: $n$ đến $6$, giá trị đến $5$. Test nhỏ dễ gặp các trường hợp đặc biệt, và khi sai thì nhìn là hiểu.

Bạn có thấy lỗi trong `bai.cpp` không? Cho ba chương trình chạy, máy sẽ tìm ra ngay một test toàn số âm: bản trâu in số âm lớn nhất, còn `bai.cpp` in $0$, vì `dap_an` bắt đầu từ $0$. Đáng lẽ phải bắt đầu từ một số rất nhỏ như `-1e18`.

## Chạy trên Linux hoặc macOS

```bash
g++ -O2 -o bai bai.cpp
g++ -O2 -o trau trau.cpp
g++ -O2 -o sinh sinh.cpp

for i in $(seq 1 2000); do
    ./sinh $i > test.inp              # tạo test thứ i
    ./bai < test.inp > bai.out        # cho hai bản chạy cùng test đó
    ./trau < test.inp > trau.out
    if ! cmp -s bai.out trau.out; then
        echo "Khác nhau ở test $i:"
        cat test.inp
        break
    fi
done
```

## Chạy trên Windows

Lưu thành `sosanh.bat`, đặt cạnh ba file `.exe`:

```text
@echo off
for /l %%i in (1,1,2000) do (
    sinh.exe %%i > test.inp
    bai.exe < test.inp > bai.out
    trau.exe < test.inp > trau.out
    fc bai.out trau.out > nul || (
        echo Khac nhau o test %%i
        type test.inp
        exit /b
    )
)
echo Khong thay khac nhau
```

## Dùng Python cho cả ba nơi

Đoạn này vừa sinh test vừa so sánh, không cần `sinh.cpp`:

```python
import random
import subprocess


def chay(chuong_trinh, test):
    """Cho chương trình chạy với test, trả về những gì nó in ra."""
    ket_qua = subprocess.run(
        [chuong_trinh], input=test, capture_output=True, text=True
    )
    return ket_qua.stdout.split()


for lan in range(1, 1001):
    # Sinh một test nhỏ
    n = random.randint(1, 6)
    a = [random.randint(-5, 5) for i in range(n)]
    test = str(n) + "\n" + " ".join(map(str, a)) + "\n"

    # Trên Windows đổi thành "bai.exe" và "trau.exe"
    cua_minh = chay("./bai", test)
    chac_dung = chay("./trau", test)
    if cua_minh != chac_dung:
        print("Khác nhau ở test:")
        print(test)
        print("Bài của mình in:", cua_minh)
        print("Bản trâu in:", chac_dung)
        break
```

## Chạy mãi không thấy khác nhau

- Tạo test đặc biệt hơn: mọi số bằng nhau, dãy tăng, dãy giảm, chỉ có hai giá trị.
- Tăng $n$ lên một chút.
- Bản trâu có thể sai giống hệt bản kia vì cùng hiểu nhầm đề. Đọc lại đề.
- Lỗi chỉ có ở test lớn: tràn số, mảng thiếu ô, quá thời gian. Sinh một test lớn nhất và chạy riêng.
