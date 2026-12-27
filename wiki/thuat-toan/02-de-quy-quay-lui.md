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

## Chọn hoặc không chọn

Bài dễ nhất để làm quen: cho $n$ số, đếm số cách chọn ra vài số có tổng đúng bằng $S$. Mỗi số chỉ có hai khả năng, chọn hoặc không chọn.

```text
Nhập:
5 10
1 2 3 4 5

In ra:
3
```

Ba cách đó là $1 + 4 + 5$, $2 + 3 + 5$ và $1 + 2 + 3 + 4$.

```cpp
#include <bits/stdc++.h>
using namespace std;

int n, S;
int a[25];
int so_cach = 0;

// Xét số thứ i. Các số đã chọn trước đó có tổng bằng tong
void thu(int i, int tong) {
    if (i > n) {                 // đã xét hết n số
        if (tong == S) {
            so_cach++;
        }
        return;
    }
    thu(i + 1, tong);            // khả năng 1: không chọn a[i]
    thu(i + 1, tong + a[i]);     // khả năng 2: chọn a[i]
}

int main() {
    cin >> n >> S;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }

    thu(1, 0);                   // bắt đầu từ số thứ 1, chưa chọn gì nên tổng là 0
    cout << so_cach;
    return 0;
}
```

Mỗi số có hai khả năng nên có $2^n$ trường hợp. Với $n = 20$ là khoảng một triệu.

## Liệt kê hoán vị

In mọi cách xếp thứ tự của các số từ $1$ đến $n$. Lần này mỗi vị trí có nhiều lựa chọn, và số nào dùng rồi thì không được dùng nữa.

```text
Nhập:
3

In ra:
1 2 3
1 3 2
2 1 3
2 3 1
3 1 2
3 2 1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int n;
int chon[15];         // chon[i] = số đang đặt ở vị trí i
bool da_dung[15];     // da_dung[x] = true nếu số x đã được đặt ở đâu đó

// Đặt một số vào vị trí i, rồi làm tiếp các vị trí sau
void thu(int i) {
    if (i > n) {                      // đã đặt đủ n vị trí: in ra
        for (int j = 1; j <= n; j++) {
            cout << chon[j] << " ";
        }
        cout << "\n";
        return;
    }

    for (int x = 1; x <= n; x++) {
        if (da_dung[x] == false) {
            chon[i] = x;              // chọn x cho vị trí i
            da_dung[x] = true;

            thu(i + 1);               // đặt tiếp vị trí sau

            da_dung[x] = false;       // bỏ chọn, để vòng lặp thử số khác
        }
    }
}

int main() {
    cin >> n;
    thu(1);
    return 0;
}
```

Với $n = 3$, chương trình chạy như sau. `thu(1)` đặt số 1, `thu(2)` đặt số 2, `thu(3)` đặt số 3, đủ rồi nên in `1 2 3`. Nó quay lui: bỏ số 3, vị trí 3 không còn số nào khác để thử nên lùi về vị trí 2, bỏ số 2 và thử số 3. Vị trí 3 nhận số 2, in `1 3 2`. Cứ thế cho tới hết.

C++ cũng có sẵn hàm `next_permutation`, đổi dãy sang cách xếp kế tiếp và trả về `false` khi đã hết:

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int a[] = {1, 2, 3};      // phải bắt đầu từ thứ tự tăng dần
    do {
        // dùng thứ tự hiện tại của dãy a, ở đây chỉ in ra
        cout << a[0] << " " << a[1] << " " << a[2] << "\n";
    } while (next_permutation(a, a + 3));
    return 0;
}
```

## Duyệt mọi tập con bằng bit

Cách này không cần đệ quy. Viết một số ở hệ nhị phân, mỗi chữ số $1$ nghĩa là "có chọn". Với ba phần tử `a[0]`, `a[1]`, `a[2]`:

| `tap` | Hệ nhị phân | Các phần tử được chọn |
|---|---|---|
| 0 | `000` | không có |
| 1 | `001` | `a[0]` |
| 2 | `010` | `a[1]` |
| 3 | `011` | `a[0]`, `a[1]` |
| 4 | `100` | `a[2]` |
| 5 | `101` | `a[0]`, `a[2]` |
| 6 | `110` | `a[1]`, `a[2]` |
| 7 | `111` | cả ba |

Vậy chỉ cần cho `tap` chạy từ $0$ đến $2^n - 1$ là gặp đủ mọi tập con. Đây là bài đếm số cách ở trên, viết theo kiểu này:

```text
Nhập:
5 10
1 2 3 4 5

In ra:
3
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, S;
    int a[25];
    cin >> n >> S;
    for (int i = 0; i < n; i++) {
        cin >> a[i];
    }

    int so_cach = 0;
    int so_tap = 1 << n;                 // 1 << n chính là 2 mũ n
    for (int tap = 0; tap < so_tap; tap++) {
        int tong = 0;
        for (int i = 0; i < n; i++) {
            int bit = (tap >> i) & 1;    // chữ số thứ i của tap, đếm từ phải, từ 0
            if (bit == 1) {
                tong += a[i];
            }
        }
        if (tong == S) {
            so_cach++;
        }
    }
    cout << so_cach;
    return 0;
}
```

## Cắt nhánh

Đừng đợi đến cuối mới kiểm tra. Trong bài chọn số có tổng bằng $S$, nếu các số đều dương thì có thể dừng sớm ở hai chỗ:

```cpp
// con_lai[i] = a[i] + a[i + 1] + ... + a[n], tính sẵn trong main
void thu(int i, int tong) {
    if (tong > S) {
        return;       // đã vượt quá S, chọn thêm số dương chỉ càng lớn
    }
    if (tong + con_lai[i] < S) {
        return;       // lấy hết các số còn lại cũng không đủ S
    }
    if (i > n) {
        so_cach++;    // qua được hai câu trên thì tong đúng bằng S
        return;
    }
    thu(i + 1, tong);
    thu(i + 1, tong + a[i]);
}
```

Xếp các số giảm dần trước khi thử thì những nhánh hỏng lộ ra sớm hơn nữa.

Với bài tìm giá trị tốt nhất, giữ lại kết quả tốt nhất đã có và bỏ nhánh nào không thể tốt hơn. Cách này gọi là nhánh cận.

## Khi nào phải đổi cách

Nếu nhiều nhánh khác nhau dẫn về cùng một trạng thái, bạn đang tính lại một thứ nhiều lần. Hãy lưu kết quả của trạng thái đó, và bạn có [quy hoạch động](/wiki/quy-hoach-dong/).
