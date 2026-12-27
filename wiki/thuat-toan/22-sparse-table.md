---
title: Sparse table
topic: Cấu trúc dữ liệu
summary: Dãy không đổi, hỏi nhỏ nhất trên đoạn hàng triệu lần, mỗi lần O(1). Cùng ý tưởng cho tổ tiên chung trên cây.
keywords: sparse table, rmq, lca, to tien chung, binary lifting, nhay nhi phan
---
Dùng khi dãy **không bị sửa** và có rất nhiều câu hỏi "số nhỏ nhất từ vị trí này đến vị trí kia".

## Ý tưởng

Tính sẵn số nhỏ nhất của mọi đoạn dài $1, 2, 4, 8, \dots$ Đoạn dài 8 gồm hai đoạn dài 4, nên bảng sau tính được từ bảng trước.

Khi hỏi một đoạn, lấy **hai đoạn dài bằng luỹ thừa của 2** phủ kín nó, một đoạn sát bên trái, một đoạn sát bên phải. Ví dụ đoạn từ 3 đến 8 dài 6: lấy đoạn dài 4 từ 3 đến 6 và đoạn dài 4 từ 5 đến 8. Hai đoạn đè lên nhau cũng không sao, vì xét một số hai lần thì số nhỏ nhất vẫn vậy.

```text
Nhập:
8 3
5 2 7 9 4 6 8 3
3 7
1 4
4 4

In ra:
4
2
9
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// nho_nhat[k][i] = số nhỏ nhất trong 2^k số bắt đầu từ vị trí i
int nho_nhat[20][1000005];

// mu[d] = số k lớn nhất mà 2^k không vượt quá d
int mu[1000005];

int main() {
    int n, q;
    cin >> n >> q;
    for (int i = 1; i <= n; i++) {
        cin >> nho_nhat[0][i];                    // đoạn dài 1: chính là số đó
    }

    // Đoạn dài 2^k gồm hai đoạn dài 2^(k-1) nối nhau
    for (int k = 1; (1 << k) <= n; k++) {
        int nua = 1 << (k - 1);                   // độ dài của mỗi nửa
        for (int i = 1; i + 2 * nua - 1 <= n; i++) {
            int nua_dau = nho_nhat[k - 1][i];
            int nua_sau = nho_nhat[k - 1][i + nua];
            nho_nhat[k][i] = min(nua_dau, nua_sau);
        }
    }

    mu[1] = 0;
    for (int d = 2; d <= n; d++) {
        mu[d] = mu[d / 2] + 1;
    }

    for (int lan = 1; lan <= q; lan++) {
        int trai, phai;
        cin >> trai >> phai;
        int k = mu[phai - trai + 1];
        int doan_trai = nho_nhat[k][trai];                    // bắt đầu ở trai
        int doan_phai = nho_nhat[k][phai - (1 << k) + 1];     // kết thúc ở phai
        cout << min(doan_trai, doan_phai) << "\n";
    }
    return 0;
}
```

`1 << k` là $2^k$. Chuẩn bị mất $O(n \log n)$ thời gian và bộ nhớ, mỗi câu hỏi chỉ $O(1)$.

Cách này dùng được cho nhỏ nhất, lớn nhất và ƯCLN. Với **tổng** thì sai, vì phần đè lên nhau bị cộng hai lần, hãy dùng [mảng cộng dồn](/wiki/mang-cong-don/). Dãy có sửa thì dùng [segment tree](/wiki/segment-tree/).

## Cùng ý tưởng trên cây: tổ tiên chung gần nhất

Cho cây có gốc là đỉnh 1. Tổ tiên chung gần nhất (LCA) của hai đỉnh là đỉnh thấp nhất mà cả hai đều nằm bên dưới nó.

Leo lên từng đời một thì chậm. Ta tính sẵn: từ mỗi đỉnh, leo lên $1, 2, 4, 8, \dots$ đời thì tới đâu. Leo 13 đời thì chỉ cần ba bước nhảy: 8, 4 và 1.

```text
Nhập:
7 3
1 2
1 3
2 4
2 5
5 6
3 7
4 6
6 2
4 7

In ra:
2
2
1
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const int LOG = 17;              // 2^17 = 131072, lớn hơn số đỉnh
vector<int> ke[100005];
int to_tien[LOG + 1][100005];    // to_tien[k][u] = leo từ u lên 2^k đời thì tới đâu
int do_sau[100005];              // gốc sâu 0, con của gốc sâu 1, ...

void dfs(int u, int cha) {
    to_tien[0][u] = cha;
    for (int k = 1; k <= LOG; k++) {
        int nua_duong = to_tien[k - 1][u];            // leo 2^(k-1) đời
        to_tien[k][u] = to_tien[k - 1][nua_duong];    // rồi thêm 2^(k-1) đời nữa
    }
    for (int v : ke[u]) {
        if (v != cha) {
            do_sau[v] = do_sau[u] + 1;
            dfs(v, u);
        }
    }
}

int to_tien_chung(int u, int v) {
    if (do_sau[u] < do_sau[v]) {
        swap(u, v);                                   // cho u là đỉnh sâu hơn
    }

    // Bước 1: đưa u lên ngang hàng với v
    for (int k = LOG; k >= 0; k--) {
        if (do_sau[u] - (1 << k) >= do_sau[v]) {
            u = to_tien[k][u];
        }
    }
    if (u == v) {
        return u;
    }

    // Bước 2: cùng leo lên, chỉ nhảy khi hai bên chưa gặp nhau
    for (int k = LOG; k >= 0; k--) {
        if (to_tien[k][u] != to_tien[k][v]) {
            u = to_tien[k][u];
            v = to_tien[k][v];
        }
    }
    return to_tien[0][u];                             // lên thêm một đời là gặp
}

int main() {
    int n, q;
    cin >> n >> q;
    for (int i = 1; i < n; i++) {
        int u, v;
        cin >> u >> v;
        ke[u].push_back(v);
        ke[v].push_back(u);
    }

    // Cho cha của gốc là chính nó, để leo quá cũng không ra ngoài cây
    dfs(1, 1);

    for (int lan = 1; lan <= q; lan++) {
        int u, v;
        cin >> u >> v;
        cout << to_tien_chung(u, v) << "\n";
    }
    return 0;
}
```

Biết tổ tiên chung `t` của `u` và `v` thì tính được ngay số cạnh trên đường đi giữa chúng: `do_sau[u] + do_sau[v] - 2 * do_sau[t]`. Cạnh có độ dài thì thay độ sâu bằng tổng độ dài từ gốc.
