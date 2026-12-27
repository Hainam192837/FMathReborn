---
title: Đường đi ngắn nhất: Dijkstra và Floyd
topic: Đồ thị
summary: Tìm đường ngắn nhất khi các cạnh có độ dài khác nhau.
keywords: dijkstra, floyd, warshall, shortest path, bellman ford, duong di ngan nhat, 0-1 bfs
---
## Dijkstra

Tìm đường ngắn nhất từ một đỉnh đến mọi đỉnh khác, khi các cạnh có độ dài **không âm**. Cách làm:

1. Trong các đỉnh đang chờ, lấy ra đỉnh `u` **gần nhất**. Khoảng cách tới `u` giờ đã chắc chắn, không thể ngắn hơn nữa.
2. Thử đi tiếp từ `u` sang từng đỉnh kề. Đường qua `u` ngắn hơn đường đang biết thì ghi lại.
3. Lặp lại tới khi không còn đỉnh nào chờ.

Dòng đầu cho số đỉnh, số cạnh và đỉnh xuất phát. Mỗi cạnh gồm hai đầu và độ dài. Không tới được thì in $-1$.

```text
Nhập:
5 5 1
1 2 4
1 3 1
3 2 2
2 4 5
3 4 8

In ra:
0 3 1 8 -1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct Canh {
    int den;                 // cạnh này đi tới đỉnh nào
    long long dai;           // và dài bao nhiêu
};

const long long VO_CUNG = 1000000000000000000;     // 10^18, nghĩa là chưa tới được

vector<Canh> ke[100005];             // ke[u] = các cạnh đi ra từ u
long long khoang_cach[100005];

int main() {
    int n, m, xuat_phat;
    cin >> n >> m >> xuat_phat;
    for (int i = 1; i <= m; i++) {
        int u, v;
        long long dai;
        cin >> u >> v >> dai;
        ke[u].push_back({v, dai});
        ke[v].push_back({u, dai});   // cạnh một chiều thì bỏ dòng này
    }

    for (int u = 1; u <= n; u++) {
        khoang_cach[u] = VO_CUNG;
    }
    khoang_cach[xuat_phat] = 0;

    // Các đỉnh đang chờ, mỗi phần tử là cặp (khoảng cách, đỉnh).
    // set luôn xếp tăng dần nên phần tử đầu tiên là đỉnh gần nhất.
    set<pair<long long, int>> dang_cho;
    dang_cho.insert({0, xuat_phat});

    while (!dang_cho.empty()) {
        // Bước 1: lấy ra đỉnh gần nhất
        int u = dang_cho.begin()->second;
        dang_cho.erase(dang_cho.begin());

        // Bước 2: thử đi tiếp từ u
        for (Canh canh : ke[u]) {
            int v = canh.den;
            long long qua_u = khoang_cach[u] + canh.dai;
            if (qua_u < khoang_cach[v]) {
                dang_cho.erase({khoang_cach[v], v});     // bỏ khoảng cách cũ của v
                khoang_cach[v] = qua_u;
                dang_cho.insert({khoang_cach[v], v});    // chờ với khoảng cách mới
            }
        }
    }

    for (int u = 1; u <= n; u++) {
        if (khoang_cach[u] == VO_CUNG) {
            cout << -1 << " ";
        } else {
            cout << khoang_cach[u] << " ";
        }
    }
    return 0;
}
```

Chạy tay với ví dụ, xuất phát từ đỉnh 1:

| Lấy ra đỉnh | Khoảng cách | Cập nhật được |
|---|---|---|
| 1 | 0 | đỉnh 2 là 4, đỉnh 3 là 1 |
| 3 | 1 | đỉnh 2 là $1 + 2 = 3$, đỉnh 4 là $1 + 8 = 9$ |
| 2 | 3 | đỉnh 4 là $3 + 5 = 8$ |
| 4 | 8 | |

Độ phức tạp $O((n + m) \log n)$. Khoảng cách phải để kiểu `long long`: đường đi $10^5$ cạnh, mỗi cạnh dài $10^9$, là $10^{14}$.

Nhiều sách viết bằng `priority_queue` thay cho `set`. Cách đó nhanh hơn một chút, nhưng `priority_queue` không xoá được khoảng cách cũ nên phải tự kiểm tra để bỏ qua nó.

## In ra đường đi

Thêm một mảng `truoc`: mỗi lần cập nhật khoảng cách của `v` thì ghi `truoc[v] = u`, nghĩa là "tới `v` từ `u`". Sau đó đi ngược từ đích về nơi xuất phát:

```cpp
vector<int> duong_di;
int dang_o = dich;
while (dang_o != xuat_phat) {
    duong_di.push_back(dang_o);
    dang_o = truoc[dang_o];          // lùi lại một bước
}
duong_di.push_back(xuat_phat);
reverse(duong_di.begin(), duong_di.end());   // vừa đi ngược nên phải đảo lại
```

Nhớ kiểm tra có đường tới đích trước, nếu không vòng lặp này chạy mãi.

## Floyd: mọi cặp đỉnh, khi n không quá 400

Floyd tính khoảng cách giữa **mọi** cặp đỉnh bằng một bảng. Ý tưởng: lần lượt cho phép đi qua đỉnh 1, đỉnh 2, và cứ thế. Mỗi lần có thêm một đỉnh trung gian, xem đi vòng qua nó có ngắn hơn không.

```text
Nhập:
4 4
1 2 5
2 3 1
1 3 9
3 4 2

In ra:
0 5 6 8
5 0 1 3
6 1 0 2
8 3 2 0
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long VO_CUNG = 1000000000000000000;     // 10^18, nghĩa là chưa có đường
long long kc[405][405];           // kc[i][j] = khoảng cách từ i đến j

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= n; j++) {
            if (i == j) {
                kc[i][j] = 0;
            } else {
                kc[i][j] = VO_CUNG;
            }
        }
    }
    for (int i = 1; i <= m; i++) {
        int u, v;
        long long dai;
        cin >> u >> v >> dai;
        // Nhiều cạnh nối cùng hai đỉnh thì giữ cạnh ngắn nhất
        kc[u][v] = min(kc[u][v], dai);
        kc[v][u] = min(kc[v][u], dai);
    }

    // giua là đỉnh trung gian, phải ở vòng ngoài cùng
    for (int giua = 1; giua <= n; giua++) {
        for (int i = 1; i <= n; i++) {
            for (int j = 1; j <= n; j++) {
                long long di_vong = kc[i][giua] + kc[giua][j];
                kc[i][j] = min(kc[i][j], di_vong);
            }
        }
    }

    for (int i = 1; i <= n; i++) {
        for (int j = 1; j <= n; j++) {
            if (kc[i][j] == VO_CUNG) {
                cout << -1 << " ";
            } else {
                cout << kc[i][j] << " ";
            }
        }
        cout << "\n";
    }
    return 0;
}
```

Vòng lặp của đỉnh trung gian phải ở **ngoài cùng**, đặt sai chỗ là ra kết quả sai. `VO_CUNG` phải chọn sao cho cộng hai lần không tràn, $10^{18}$ là vừa đẹp.

## Các trường hợp khác

- Mọi cạnh dài bằng nhau: [BFS](/wiki/bfs-dfs/) là đủ và nhanh hơn.
- Cạnh chỉ dài $0$ hoặc $1$: BFS với `deque`, đi qua cạnh $0$ thì thêm vào đầu, cạnh $1$ thì thêm vào cuối.
- Có cạnh âm: dùng Bellman-Ford, lặp $n - 1$ lần qua mọi cạnh, mất $O(n \cdot m)$. Lần thứ $n$ vẫn còn cập nhật được nghĩa là có chu trình âm.
- Trạng thái không chỉ là đỉnh ("còn $k$ vé miễn phí"): coi mỗi cặp (đỉnh, số vé còn lại) là một đỉnh mới rồi chạy Dijkstra như thường.
