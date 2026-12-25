---
title: Sinh test và đối chiếu với bản trâu
topic: Tìm lỗi
summary: Cho máy tự tìm test làm bài của bạn sai, thay vì ngồi nhìn code.
keywords: stress test, brute force, trau, so sanh, sinh test, random, doi chieu
---
Bài bị WA mà không biết sai ở đâu? Viết thêm một bản chậm nhưng chắc chắn đúng, rồi cho hai bản chạy trên hàng nghìn test nhỏ ngẫu nhiên. Test đầu tiên hai bản khác nhau chính là thứ bạn cần.

## Cần ba chương trình

1. `bai`: bài của bạn.
2. `trau`: thử mọi cách, càng đơn giản càng tốt. Không cần nhanh.
3. `sinh`: tạo một test ngẫu nhiên.

Chương trình sinh test nhận một số làm hạt giống, để cùng một số thì luôn ra cùng một test:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main(int argc, char **argv) {
    mt19937 rng(atoi(argv[1]));
    auto pick = [&](int low, int high) {
        return uniform_int_distribution<int>(low, high)(rng);
    };
    int n = pick(1, 6);
    cout << n << '\n';
    for (int i = 0; i < n; i++) cout << pick(-5, 5) << " \n"[i == n - 1];
}
```

Dùng số **nhỏ**: $n$ đến $6$, giá trị đến $5$. Test nhỏ dễ có các giá trị trùng nhau, và khi sai thì nhìn là hiểu.

## Chạy trên Linux hoặc macOS

```bash
g++ -O2 -o bai bai.cpp
g++ -O2 -o trau trau.cpp
g++ -O2 -o sinh sinh.cpp
for i in $(seq 1 2000); do
    ./sinh $i > test.inp
    ./bai < test.inp > bai.out
    ./trau < test.inp > trau.out
    if ! cmp -s bai.out trau.out; then
        echo "Khác nhau ở test $i"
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

```python
import random
import subprocess

for seed in range(1, 1001):
    random.seed(seed)
    n = random.randint(1, 6)
    a = [random.randint(-5, 5) for _ in range(n)]
    test = f"{n}\n{' '.join(map(str, a))}\n"
    outputs = [
        subprocess.run([program], input=test, capture_output=True, text=True).stdout.split()
        for program in ("./bai", "./trau")  # Windows: "bai.exe", "trau.exe"
    ]
    if outputs[0] != outputs[1]:
        print(test, outputs)
        break
```

## Chạy mãi không thấy khác nhau

- Tạo test đặc biệt hơn: mọi số bằng nhau, dãy tăng, dãy giảm, chỉ có hai giá trị.
- Tăng $n$ lên một chút.
- Bản trâu có thể sai giống hệt bản kia vì cùng hiểu nhầm đề. Đọc lại đề.
- Lỗi chỉ có ở test lớn: tràn số, mảng thiếu ô, quá thời gian. Sinh một test lớn nhất và chạy riêng.
