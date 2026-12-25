---
title: Đệ quy và quay lui
topic: Nền tảng
summary: Liệt kê mọi tập con, mọi hoán vị, rồi cắt bớt những nhánh chắc chắn hỏng.
keywords: backtracking, quay lui, vet can, trau, hoan vi, to hop, nhanh can, bitmask
---
Quay lui là thử từng lựa chọn, đi tiếp, rồi trả lại như cũ để thử lựa chọn khác. Khi $n$ nhỏ (khoảng $20$ trở xuống), đây thường là lời giải đúng. Khi $n$ lớn, nó vẫn đáng viết để ăn điểm các test nhỏ.

## Khung chung

```text
thử(vị trí i):
    nếu đã chọn xong mọi vị trí: ghi nhận kết quả, quay về
    với mỗi lựa chọn hợp lệ cho vị trí i:
        chọn nó
        thử(i + 1)
        bỏ chọn
```

Dòng "bỏ chọn" là dòng hay quên nhất. Trước và sau lời gọi `thử(i + 1)`, mọi biến phải giống hệt nhau.

## Liệt kê hoán vị

```cpp
#include <bits/stdc++.h>
using namespace std;

int n, p[12];
bool used[12];

void go(int i) {
    if (i > n) {
        for (int j = 1; j <= n; j++) cout << p[j] << " \n"[j == n];
        return;
    }
    for (int x = 1; x <= n; x++) {
        if (used[x]) continue;
        used[x] = true;
        p[i] = x;
        go(i + 1);
        used[x] = false;
    }
}

int main() {
    cin >> n;
    go(1);
}
```

Nếu chỉ cần duyệt các hoán vị, C++ có sẵn `next_permutation`:

```cpp
sort(a.begin(), a.end());
do {
    // dùng thứ tự hiện tại của a
} while (next_permutation(a.begin(), a.end()));
```

## Duyệt mọi tập con bằng bit

Mỗi số từ $0$ đến $2^n - 1$ ứng với một tập con: bit thứ $i$ bằng $1$ nghĩa là có chọn phần tử $i$. Không cần đệ quy.

```cpp
for (int mask = 0; mask < (1 << n); mask++) {
    long long sum = 0;
    for (int i = 0; i < n; i++)
        if (mask >> i & 1) sum += a[i];
    // sum là tổng của tập con này
}
```

## Cắt nhánh

Đừng đợi đến cuối mới kiểm tra. Ví dụ tìm cách chọn vài số có tổng đúng bằng $S$, các số đều dương:

- Tổng hiện tại đã lớn hơn $S$ thì dừng ngay.
- Tổng hiện tại cộng tất cả số còn lại vẫn nhỏ hơn $S$ thì cũng dừng.
- Xếp các số giảm dần trước khi thử, những nhánh hỏng sẽ lộ ra sớm hơn.

Với bài tìm giá trị tốt nhất, giữ lại kết quả tốt nhất đã có và bỏ nhánh nào không thể tốt hơn. Cách này gọi là nhánh cận.

## Khi nào phải đổi cách

Nếu nhiều nhánh khác nhau dẫn về cùng một trạng thái, bạn đang tính lại một thứ nhiều lần. Hãy lưu kết quả của trạng thái đó, và bạn có [quy hoạch động](/wiki/quy-hoach-dong/).
