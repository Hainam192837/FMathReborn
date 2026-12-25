---
title: Duyệt đồ thị: BFS và DFS
topic: Đồ thị
summary: Loang trên bảng, đếm vùng liên thông, tìm đường đi ít bước nhất.
keywords: bfs, dfs, loang, flood fill, lien thong, me cung, duong di ngan nhat, do thi hai phia
problems: fmmecung
---
## Lưu đồ thị

Dùng danh sách kề: `adj[u]` chứa các đỉnh nối với `u`. Tốn $O(n + m)$ bộ nhớ, trong khi ma trận kề tốn $O(n^2)$.

```cpp
vector<vector<int>> adj(n + 1);
for (int i = 0; i < m; i++) {
    int u, v;
    cin >> u >> v;
    adj[u].push_back(v);
    adj[v].push_back(u);  // bỏ dòng này nếu cạnh một chiều
}
```

## BFS: đường đi ít cạnh nhất

BFS thăm các đỉnh theo từng lớp: cách $1$ bước, rồi $2$ bước, và cứ thế. Vì vậy lần đầu tới một đỉnh cũng là lần ngắn nhất.

```cpp
vector<int> dist(n + 1, -1);
queue<int> q;
dist[start] = 0;
q.push(start);
while (!q.empty()) {
    int u = q.front();
    q.pop();
    for (int v : adj[u])
        if (dist[v] == -1) {
            dist[v] = dist[u] + 1;
            q.push(v);
        }
}
```

Đánh dấu **lúc đưa vào hàng đợi**, không phải lúc lấy ra. Đánh dấu muộn thì một đỉnh vào hàng đợi nhiều lần, và hàng đợi phình to.

## BFS trên bảng

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<string> g(n);
    for (auto &row : g) cin >> row;
    const int dx[] = {-1, 1, 0, 0}, dy[] = {0, 0, -1, 1};

    vector<vector<int>> dist(n, vector<int>(m, -1));
    queue<pair<int, int>> q;
    dist[0][0] = 0;
    q.push({0, 0});
    while (!q.empty()) {
        int x = q.front().first, y = q.front().second;
        q.pop();
        for (int k = 0; k < 4; k++) {
            int u = x + dx[k], v = y + dy[k];
            if (u < 0 || v < 0 || u >= n || v >= m) continue;  // kiểm tra biên trước
            if (g[u][v] == '#' || dist[u][v] != -1) continue;
            dist[u][v] = dist[x][y] + 1;
            q.push({u, v});
        }
    }
    cout << dist[n - 1][m - 1];
}
```

Có nhiều điểm xuất phát (lửa cháy từ nhiều nơi) thì đưa tất cả vào hàng đợi từ đầu với khoảng cách $0$. Không cần chạy BFS nhiều lần.

## DFS: thành phần liên thông

```cpp
void dfs(int u) {
    visited[u] = true;
    for (int v : adj[u])
        if (!visited[v]) dfs(v);
}
```

Mỗi lần phải gọi `dfs` từ một đỉnh chưa thăm là gặp một thành phần mới:

```cpp
int components = 0;
for (int u = 1; u <= n; u++)
    if (!visited[u]) {
        components++;
        dfs(u);
    }
```

DFS đệ quy trên bảng $1000 \times 1000$ có thể sâu một triệu tầng và làm tràn ngăn xếp. Bảng lớn thì dùng BFS.

## Chọn cái nào

| Cần | Dùng |
|---|---|
| Ít bước nhất, mọi cạnh như nhau | BFS |
| Cạnh có độ dài khác nhau | [Dijkstra](/wiki/dijkstra/) |
| Đếm vùng, kiểm tra tới được không | Cả hai |
| Thứ tự trên cây, chu trình, sắp xếp tô pô | DFS |

## Kiểm tra đồ thị hai phía

Tô màu đỉnh đầu là $0$, các đỉnh kề là $1$, rồi luân phiên. Gặp cạnh nối hai đỉnh cùng màu thì đồ thị không phải hai phía, tức có chu trình lẻ.
