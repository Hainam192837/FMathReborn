---
title: Duyệt đồ thị: BFS và DFS
topic: Đồ thị
summary: Loang trên bảng, đếm vùng liên thông, tìm đường đi ít bước nhất.
keywords: bfs, dfs, loang, flood fill, lien thong, me cung, duong di ngan nhat, do thi hai phia
problems: fmmecung
---
## Lưu đồ thị

Đồ thị gồm các **đỉnh** (thành phố, người, ô trên bảng) và các **cạnh** nối hai đỉnh. Cách lưu gọn nhất là danh sách kề: `ke[u]` chứa các đỉnh nối trực tiếp với `u`.

Ví dụ đồ thị có 5 đỉnh với các cạnh 1–2, 1–3, 2–4, 3–4, 4–5 được lưu thành:

| `u` | `ke[u]` |
|---|---|
| 1 | 2, 3 |
| 2 | 1, 4 |
| 3 | 1, 4 |
| 4 | 2, 3, 5 |
| 5 | 4 |

## BFS: đường đi ít cạnh nhất

BFS đi theo từng lớp: trước hết là các đỉnh cách nơi xuất phát $1$ bước, rồi $2$ bước, và cứ thế. Vì vậy lần đầu tới một đỉnh cũng là lần ngắn nhất.

Dòng đầu cho số đỉnh, số cạnh và đỉnh xuất phát. In khoảng cách tới từng đỉnh, không tới được thì in $-1$.

```text
Nhập:
6 5 1
1 2
1 3
2 4
3 4
4 5

In ra:
0 1 1 2 3 -1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> ke[100005];        // ke[u] = các đỉnh nối với u
int buoc[100005];              // số bước để tới từng đỉnh, -1 là chưa tới

int main() {
    int n, m, xuat_phat;
    cin >> n >> m >> xuat_phat;
    for (int i = 1; i <= m; i++) {
        int u, v;
        cin >> u >> v;
        ke[u].push_back(v);
        ke[v].push_back(u);    // cạnh một chiều thì bỏ dòng này
    }

    for (int u = 1; u <= n; u++) {
        buoc[u] = -1;
    }

    queue<int> hang_doi;       // các đỉnh đã tới, đang chờ được đi tiếp từ đó
    hang_doi.push(xuat_phat);
    buoc[xuat_phat] = 0;

    while (!hang_doi.empty()) {
        int u = hang_doi.front();      // lấy đỉnh đứng đầu hàng
        hang_doi.pop();
        for (int v : ke[u]) {          // xét từng đỉnh v nối với u
            if (buoc[v] == -1) {       // chưa tới v bao giờ
                buoc[v] = buoc[u] + 1;
                hang_doi.push(v);
            }
        }
    }

    for (int u = 1; u <= n; u++) {
        cout << buoc[u] << " ";
    }
    return 0;
}
```

Ghi `buoc[v]` **lúc đưa vào hàng đợi**, không phải lúc lấy ra. Ghi muộn thì một đỉnh vào hàng đợi nhiều lần, và hàng đợi phình to.

## BFS trên bảng

Mê cung có $n$ hàng, $m$ cột, ô `#` là tường, ô `.` là đường. Đi từ góc trên trái đến góc dưới phải, mỗi bước sang một ô kề cạnh. Cần ít nhất bao nhiêu bước? Không đi được thì in $-1$.

```text
Nhập:
4 5
.....
.###.
...#.
.#...

In ra:
7
```

Mỗi ô là một đỉnh, hai ô kề nhau thì nối với nhau. Không cần lưu cạnh, vì từ một ô chỉ có bốn hướng để đi.

```cpp
#include <bits/stdc++.h>
using namespace std;

struct ViTri {
    int hang;
    int cot;
};

string bang[1005];
int buoc[1005][1005];

// Bốn hướng: lên, xuống, trái, phải
int doi_hang[4] = {-1, 1, 0, 0};
int doi_cot[4] = {0, 0, -1, 1};

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 0; i < n; i++) {
        cin >> bang[i];
        for (int j = 0; j < m; j++) {
            buoc[i][j] = -1;                 // chưa tới ô nào
        }
    }

    queue<ViTri> hang_doi;
    hang_doi.push({0, 0});
    buoc[0][0] = 0;

    while (!hang_doi.empty()) {
        ViTri cho_nay = hang_doi.front();
        hang_doi.pop();
        for (int huong = 0; huong < 4; huong++) {
            int hang = cho_nay.hang + doi_hang[huong];
            int cot = cho_nay.cot + doi_cot[huong];

            if (hang < 0 || hang >= n || cot < 0 || cot >= m) {
                continue;                    // ra khỏi bảng
            }
            if (bang[hang][cot] == '#') {
                continue;                    // đụng tường
            }
            if (buoc[hang][cot] != -1) {
                continue;                    // ô này đã tới rồi
            }
            buoc[hang][cot] = buoc[cho_nay.hang][cho_nay.cot] + 1;
            hang_doi.push({hang, cot});
        }
    }
    cout << buoc[n - 1][m - 1];
    return 0;
}
```

Phải kiểm tra "ra khỏi bảng" **trước**, rồi mới được nhìn vào `bang[hang][cot]`.

Có nhiều điểm xuất phát (lửa cháy từ nhiều nơi) thì đưa tất cả vào hàng đợi từ đầu với số bước bằng $0$. Không cần chạy BFS nhiều lần.

## DFS: đếm thành phần liên thông

DFS đi một mạch tới khi hết đường rồi mới quay lại. Dùng nó để đếm xem đồ thị có mấy nhóm rời nhau, trong mỗi nhóm thì đi từ đỉnh nào cũng tới được đỉnh kia.

```text
Nhập:
6 4
1 2
2 3
1 3
4 5

In ra:
3
```

Ba nhóm là $\{1, 2, 3\}$, $\{4, 5\}$ và $\{6\}$.

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> ke[100005];
bool da_tham[100005];

// Đi thăm mọi đỉnh tới được từ u
void dfs(int u) {
    da_tham[u] = true;
    for (int v : ke[u]) {
        if (da_tham[v] == false) {
            dfs(v);
        }
    }
}

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= m; i++) {
        int u, v;
        cin >> u >> v;
        ke[u].push_back(v);
        ke[v].push_back(u);
    }

    int so_nhom = 0;
    for (int u = 1; u <= n; u++) {
        if (da_tham[u] == false) {     // u không thuộc nhóm nào đã gặp
            so_nhom++;
            dfs(u);                    // thăm hết nhóm của u
        }
    }
    cout << so_nhom;
    return 0;
}
```

DFS đệ quy trên bảng $1000 \times 1000$ có thể sâu một triệu tầng và làm tràn ngăn xếp. Bảng lớn thì dùng BFS.

## Kiểm tra đồ thị hai phía

Có chia được các đỉnh thành hai đội sao cho mỗi cạnh nối hai đội khác nhau không? Cho đỉnh đầu tiên vào đội $0$, các đỉnh kề nó vào đội $1$, rồi luân phiên. Gặp cạnh nối hai đỉnh cùng đội thì không chia được.

```text
Nhập:
4 4
1 2
2 3
3 4
4 1

In ra:
YES
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> ke[100005];
int doi[100005];                 // -1 là chưa xếp đội
bool chia_duoc = true;

void xep_doi(int u, int doi_cua_u) {
    doi[u] = doi_cua_u;
    for (int v : ke[u]) {
        if (doi[v] == -1) {
            xep_doi(v, 1 - doi_cua_u);     // đội còn lại: 0 thành 1, 1 thành 0
        } else if (doi[v] == doi[u]) {
            chia_duoc = false;             // hai đầu một cạnh lại cùng đội
        }
    }
}

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= m; i++) {
        int u, v;
        cin >> u >> v;
        ke[u].push_back(v);
        ke[v].push_back(u);
    }
    for (int u = 1; u <= n; u++) {
        doi[u] = -1;
    }
    for (int u = 1; u <= n; u++) {
        if (doi[u] == -1) {
            xep_doi(u, 0);
        }
    }
    if (chia_duoc) {
        cout << "YES";
    } else {
        cout << "NO";
    }
    return 0;
}
```

## Chọn cái nào

| Cần | Dùng |
|---|---|
| Ít bước nhất, mọi cạnh như nhau | BFS |
| Cạnh có độ dài khác nhau | [Dijkstra](/wiki/dijkstra/) |
| Đếm vùng, kiểm tra tới được không | Cả hai |
| Thứ tự trên cây, chu trình, sắp xếp tô pô | DFS |
