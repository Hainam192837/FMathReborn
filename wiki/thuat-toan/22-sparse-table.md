---
title: Sparse table
topic: Cấu trúc dữ liệu
summary: Dãy không đổi, hỏi nhỏ nhất trên đoạn hàng triệu lần, mỗi lần O(1). Cùng ý tưởng cho tổ tiên chung trên cây.
keywords: sparse table, rmq, lca, to tien chung, binary lifting, nhay nhi phan
---
Tính sẵn kết quả của mọi đoạn có độ dài là luỹ thừa của $2$. Gọi $t_{k,i}$ là số nhỏ nhất trong $2^k$ phần tử bắt đầu từ $i$. Đoạn dài $2^k$ gồm hai đoạn dài $2^{k-1}$.

```cpp
struct SparseTable {
    vector<vector<int>> t;

    SparseTable(const vector<int> &a) : t(1, a) {
        int n = a.size();
        for (int k = 1; (1 << k) <= n; k++) {
            t.push_back(vector<int>(n - (1 << k) + 1));
            for (int i = 0; i + (1 << k) <= n; i++)
                t[k][i] = min(t[k - 1][i], t[k - 1][i + (1 << (k - 1))]);
        }
    }

    int query(int l, int r) {  // nhỏ nhất trong a[l..r], đánh số từ 0
        int k = 31 - __builtin_clz(r - l + 1);
        return min(t[k][l], t[k][r - (1 << k) + 1]);
    }
};
```

Hai đoạn ở dòng cuối có thể đè lên nhau. Với nhỏ nhất, lớn nhất, ƯCLN thì không sao, vì tính một phần tử hai lần không đổi kết quả. Với **tổng** thì sai, hãy dùng [mảng cộng dồn](/wiki/mang-cong-don/).

Chuẩn bị mất $O(n \log n)$ thời gian và bộ nhớ, mỗi câu hỏi $O(1)$. Dãy có sửa thì phải dùng [segment tree](/wiki/segment-tree/).

## Cùng ý tưởng trên cây: nhảy nhị phân

`up[k][u]` là tổ tiên cách $u$ đúng $2^k$ đời. Nhờ đó tìm tổ tiên chung gần nhất (LCA) của hai đỉnh trong $O(\log n)$.

```cpp
const int LOG = 17;  // 2^17 > 100000 đỉnh
vector<int> adj[100005];
int up[LOG][100005], depth_of[100005];

void dfs(int u, int parent) {
    up[0][u] = parent;
    for (int k = 1; k < LOG; k++) up[k][u] = up[k - 1][up[k - 1][u]];
    for (int v : adj[u])
        if (v != parent) {
            depth_of[v] = depth_of[u] + 1;
            dfs(v, u);
        }
}

int lca(int u, int v) {
    if (depth_of[u] < depth_of[v]) swap(u, v);
    for (int k = LOG - 1; k >= 0; k--)          // đưa u lên ngang v
        if (depth_of[u] - depth_of[v] >= (1 << k)) u = up[k][u];
    if (u == v) return u;
    for (int k = LOG - 1; k >= 0; k--)          // cùng nhảy khi chưa gặp nhau
        if (up[k][u] != up[k][v]) {
            u = up[k][u];
            v = up[k][v];
        }
    return up[0][u];
}
```

Gọi `dfs(1, 1)`: cho cha của gốc là chính nó để không bao giờ nhảy ra ngoài cây.

Khoảng cách giữa hai đỉnh trên cây là

$$depth_u + depth_v - 2 \cdot depth_{lca(u, v)}$$

Cạnh có độ dài thì thay độ sâu bằng tổng độ dài từ gốc.
