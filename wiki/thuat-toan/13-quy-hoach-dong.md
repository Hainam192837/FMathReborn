---
title: Quy hoạch động: bắt đầu từ đâu
topic: Quy hoạch động
summary: Bốn câu hỏi để biến một bài đệ quy chậm thành một bảng tính nhanh.
keywords: dynamic programming, dp, qhd, de quy co nho, memo, truy hoi
problems: fmcauthang chiecbalo5 xauconchun dpkhovstao
---
Quy hoạch động là đệ quy có ghi nhớ: mỗi bài toán con chỉ giải một lần. Khó khăn không nằm ở code mà ở chỗ gọi tên đúng bài toán con.

## Bốn câu hỏi

1. **Trạng thái**: ô thứ $i$ của bảng nghĩa là gì? Viết ra giấy một câu tiếng Việt đầy đủ. Viết không nổi thì chưa nên code.
2. **Chuyển**: bước cuối cùng để đến $i$ là gì? Mỗi khả năng của bước cuối cho một số hạng.
3. **Cơ sở**: trạng thái nhỏ nhất có giá trị bao nhiêu?
4. **Đáp số**: nằm ở ô cuối, hay là lớn nhất của cả bảng?

## Ví dụ: leo cầu thang

Có $n$ bậc, mỗi bước leo $1$, $2$ hoặc $3$ bậc. Có bao nhiêu cách leo tới bậc $n$? In kết quả chia lấy dư cho $10^9 + 7$.

1. `so_cach[i]` là số cách để đứng ở bậc `i`.
2. Bước cuối dài 1, 2 hoặc 3, tức là đến từ bậc `i - 1`, `i - 2` hoặc `i - 3`. Cộng số cách của ba bậc đó lại.
3. `so_cach[0] = 1`: có đúng một cách để đứng yên dưới đất.
4. Đáp số là `so_cach[n]`.

```text
Nhập:
4

In ra:
7
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;
long long so_cach[1000005];       // so_cach[i] = số cách để đứng ở bậc i

int main() {
    int n;
    cin >> n;
    so_cach[0] = 1;
    for (int i = 1; i <= n; i++) {
        so_cach[i] = so_cach[i - 1];              // bước cuối dài 1 bậc
        if (i >= 2) {
            so_cach[i] += so_cach[i - 2];         // bước cuối dài 2 bậc
        }
        if (i >= 3) {
            so_cach[i] += so_cach[i - 3];         // bước cuối dài 3 bậc
        }
        so_cach[i] %= MOD;
    }
    cout << so_cach[n];
    return 0;
}
```

| `i` | 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|
| `so_cach[i]` | 1 | 1 | 2 | 4 | 7 |

Có bậc bị hỏng thì để `so_cach` ở bậc đó bằng $0$. Bài toán đổi một chút, bảng cũng chỉ đổi một chút.

## Ví dụ: đi trên bảng số

Đi từ ô trên trái đến ô dưới phải, mỗi bước chỉ sang phải hoặc xuống dưới. Tìm đường đi có tổng các ô lớn nhất.

`tot_nhat[i][j]` là tổng lớn nhất khi đi tới ô ở hàng `i`, cột `j`. Muốn tới ô này chỉ có hai lối: từ ô phía trên xuống, hoặc từ ô bên trái sang. Lấy lối nào tốt hơn, rồi cộng thêm số ở ô này.

```text
Nhập:
3 3
1 5 2
4 1 1
3 2 6

In ra:
16
```

```cpp
#include <bits/stdc++.h>
using namespace std;

long long a[1005][1005];
long long tot_nhat[1005][1005];

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            cin >> a[i][j];
        }
    }

    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= m; j++) {
            if (i == 1 && j == 1) {        // ô xuất phát
                tot_nhat[i][j] = a[i][j];
            } else if (i == 1) {           // hàng đầu: chỉ từ trái sang được
                tot_nhat[i][j] = tot_nhat[i][j - 1] + a[i][j];
            } else if (j == 1) {           // cột đầu: chỉ từ trên xuống được
                tot_nhat[i][j] = tot_nhat[i - 1][j] + a[i][j];
            } else {                       // còn lại: chọn lối tốt hơn
                long long tu_tren = tot_nhat[i - 1][j];
                long long tu_trai = tot_nhat[i][j - 1];
                tot_nhat[i][j] = max(tu_tren, tu_trai) + a[i][j];
            }
        }
    }
    cout << tot_nhat[n][m];
    return 0;
}
```

Đường đi trong ví dụ là $1, 4, 3, 2, 6$.

## In ra cách làm

Bảng chỉ cho biết kết quả. Muốn in cả đường đi thì đứng ở ô cuối và đi **ngược** về ô đầu, mỗi lần xem ô này đã đến từ đâu. Thêm đoạn này vào trước `return 0;` của chương trình trên:

```cpp
string duong_di = "";
int i = n, j = m;
while (i > 1 || j > 1) {
    bool tu_tren_xuong;
    if (i == 1) {
        tu_tren_xuong = false;            // hàng đầu: chỉ có thể từ trái sang
    } else if (j == 1) {
        tu_tren_xuong = true;             // cột đầu: chỉ có thể từ trên xuống
    } else {
        tu_tren_xuong = tot_nhat[i - 1][j] > tot_nhat[i][j - 1];
    }

    if (tu_tren_xuong) {
        duong_di += 'X';                  // X là xuống dưới
        i--;
    } else {
        duong_di += 'P';                  // P là sang phải
        j--;
    }
}
reverse(duong_di.begin(), duong_di.end());   // vừa đi ngược nên phải đảo lại
cout << "\n" << duong_di;
```

Với ví dụ trên, đoạn này in thêm `XXPP`.

## Cách viết bằng đệ quy có nhớ

Cũng bài leo cầu thang, viết thẳng theo suy nghĩ "muốn biết bậc `i` thì hỏi ba bậc dưới nó". Bậc nào tính rồi thì ghi lại, lần sau lấy ra dùng.

```text
Nhập:
4

In ra:
7
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 1000000007;
long long da_nho[100005];         // -1 nghĩa là chưa tính

long long so_cach(int i) {
    if (i < 0) {
        return 0;                 // không có bậc âm
    }
    if (i == 0) {
        return 1;
    }
    if (da_nho[i] != -1) {
        return da_nho[i];         // đã tính rồi, lấy ra dùng luôn
    }
    da_nho[i] = (so_cach(i - 1) + so_cach(i - 2) + so_cach(i - 3)) % MOD;
    return da_nho[i];
}

int main() {
    int n;
    cin >> n;
    for (int i = 0; i <= n; i++) {
        da_nho[i] = -1;
    }
    cout << so_cach(n);
    return 0;
}
```

- **Đệ quy có nhớ** dễ viết khi thứ tự tính không rõ ràng, và chỉ tính những trạng thái thật sự cần.
- **Vòng lặp** nhanh hơn, không lo tràn ngăn xếp, và dễ tiết kiệm bộ nhớ.

## Khi bí

- Thêm một chiều cho trạng thái: "đến $i$ **và** đã dùng $k$ lượt", "đến $i$ **và** phần tử cuối có được chọn không".
- Thử định nghĩa trạng thái là kết quả tốt nhất **kết thúc đúng tại** $i$, thay vì trong $i$ phần tử đầu.
- Nhìn giới hạn: tích các chiều của bảng nhân với số cách chuyển phải vừa thời gian, xem [độ phức tạp](/wiki/do-phuc-tap/).
