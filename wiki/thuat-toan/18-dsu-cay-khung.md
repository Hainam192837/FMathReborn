---
title: DSU và cây khung nhỏ nhất
topic: Đồ thị
summary: Gộp nhóm và hỏi hai phần tử có cùng nhóm không, gần như tức thì.
keywords: dsu, union find, disjoint set, kruskal, cay khung, mst, minimum spanning tree
---
DSU (disjoint set union) giữ các nhóm rời nhau. Nó làm hai việc: gộp hai nhóm, và cho biết một phần tử thuộc nhóm nào.

```cpp
struct DSU {
    vector<int> parent, size;

    DSU(int n) : parent(n + 1), size(n + 1, 1) {
        iota(parent.begin(), parent.end(), 0);
    }

    int find(int u) {
        return parent[u] == u ? u : parent[u] = find(parent[u]);
    }

    bool join(int u, int v) {
        u = find(u);
        v = find(v);
        if (u == v) return false;  // đã cùng nhóm
        if (size[u] < size[v]) swap(u, v);
        parent[v] = u;
        size[u] += size[v];
        return true;
    }
};
```

Hai mẹo làm nó nhanh: `find` nối thẳng mọi đỉnh trên đường đi về gốc, và nhóm nhỏ luôn nhập vào nhóm lớn. Mỗi thao tác coi như $O(1)$.

`join` trả về `false` khi hai đỉnh đã cùng nhóm. Với đồ thị, điều đó có nghĩa cạnh này tạo thành chu trình.

## Kruskal: nối mọi đỉnh với chi phí ít nhất

Xét các cạnh từ rẻ đến đắt, lấy cạnh nào nối được hai nhóm khác nhau.

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> parent;

int find_root(int u) {
    return parent[u] == u ? u : parent[u] = find_root(parent[u]);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<array<int, 3>> edges(m);
    for (auto &e : edges) cin >> e[1] >> e[2] >> e[0];  // e[0] là chi phí
    sort(edges.begin(), edges.end());

    parent.resize(n + 1);
    iota(parent.begin(), parent.end(), 0);
    long long total = 0;
    int used = 0;
    for (auto &e : edges) {
        int u = find_root(e[1]), v = find_root(e[2]);
        if (u == v) continue;
        parent[u] = v;
        total += e[0];
        used++;
    }
    if (used < n - 1) cout << -1;  // đồ thị không liên thông
    else cout << total;
}
```

Muốn cây khung **lớn nhất** thì xếp cạnh giảm dần.

## Làm ngược thời gian

DSU chỉ gộp được, không tách được. Đề cho lần lượt **xoá** các cạnh và hỏi số nhóm sau mỗi lần? Đọc hết các lệnh, bắt đầu từ trạng thái cuối cùng, rồi đi ngược lại: xoá trở thành thêm.

## Những câu hỏi DSU trả lời được

- Sau mỗi lần nối, còn bao nhiêu nhóm? Bắt đầu từ $n$, mỗi `join` thành công thì trừ $1$.
- Nhóm lớn nhất có bao nhiêu phần tử? Nhìn `size` của gốc sau mỗi lần gộp.
- Đường đi giữa $u$ và $v$ sao cho cạnh dài nhất trên đường là nhỏ nhất? Thêm cạnh theo thứ tự tăng dần, dừng khi $u$ và $v$ vừa chung nhóm.
