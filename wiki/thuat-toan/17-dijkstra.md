---
title: Đường đi ngắn nhất: Dijkstra và Floyd
topic: Đồ thị
summary: Tìm đường ngắn nhất khi các cạnh có độ dài khác nhau.
keywords: dijkstra, floyd, warshall, shortest path, bellman ford, duong di ngan nhat, 0-1 bfs
---
## Dijkstra

Từ một đỉnh xuất phát đến mọi đỉnh, các cạnh có độ dài **không âm**. Mỗi lần lấy đỉnh gần nhất chưa chốt, chốt nó, rồi thử đi tiếp từ nó.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, s;
    cin >> n >> m >> s;
    vector<vector<pair<int, int>>> adj(n + 1);
    while (m--) {
        int u, v, w;
        cin >> u >> v >> w;
        adj[u].push_back({v, w});
        adj[v].push_back({u, w});
    }

    const long long INF = 4e18;
    vector<long long> dist(n + 1, INF);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<pair<long long, int>>> q;
    dist[s] = 0;
    q.push({0, s});
    while (!q.empty()) {
        long long d = q.top().first;
        int u = q.top().second;
        q.pop();
        if (d != dist[u]) continue;  // bản cũ, đã có đường ngắn hơn
        for (auto &e : adj[u]) {
            int v = e.first;
            if (d + e.second < dist[v]) {
                dist[v] = d + e.second;
                q.push({dist[v], v});
            }
        }
    }
    for (int u = 1; u <= n; u++) cout << (dist[u] == INF ? -1 : dist[u]) << ' ';
}
```

Độ phức tạp $O((n + m) \log n)$. Ba chỗ hay sai:

- Thiếu dòng `if (d != dist[u]) continue;`: vẫn đúng nhưng có thể chậm đến mức TLE.
- `priority_queue` mặc định lấy phần tử **lớn nhất**, phải có `greater<...>`.
- `dist` để kiểu `int`: đường đi dài $10^5$ cạnh, mỗi cạnh $10^9$, là $10^{14}$.

## Lần lại đường đi

Thêm mảng `from`, mỗi khi cập nhật `dist[v]` thì ghi `from[v] = u`. Sau đó đi từ đích về nguồn rồi đảo lại.

## Floyd: mọi cặp đỉnh, $n \le 400$

```cpp
// d[i][i] = 0, d[i][j] = độ dài cạnh, không có cạnh thì là INF = 1e18
for (int k = 1; k <= n; k++)
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= n; j++)
            d[i][j] = min(d[i][j], d[i][k] + d[k][j]);
```

Đỉnh trung gian `k` phải ở vòng **ngoài cùng**. Chọn `INF` sao cho `INF + INF` không tràn, $10^{18}$ là vừa đẹp. Có nhiều cạnh nối cùng một cặp đỉnh thì giữ cạnh ngắn nhất khi đọc.

## Các trường hợp khác

- Mọi cạnh dài bằng nhau: [BFS](/wiki/bfs-dfs/) là đủ và nhanh hơn.
- Cạnh chỉ dài $0$ hoặc $1$: BFS với `deque`, đi qua cạnh $0$ thì thêm vào đầu, cạnh $1$ thì thêm vào cuối.
- Có cạnh âm: dùng Bellman-Ford, lặp $n - 1$ lần qua mọi cạnh, mất $O(n \cdot m)$. Lần thứ $n$ vẫn còn cập nhật được nghĩa là có chu trình âm.
- Trạng thái không chỉ là đỉnh ("còn $k$ vé miễn phí"): coi mỗi cặp (đỉnh, số vé còn lại) là một đỉnh mới rồi chạy Dijkstra như thường.
