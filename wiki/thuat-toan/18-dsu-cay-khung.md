---
title: DSU và cây khung nhỏ nhất
topic: Đồ thị
summary: Gộp nhóm và hỏi hai phần tử có cùng nhóm không, gần như tức thì.
keywords: dsu, union find, disjoint set, kruskal, cay khung, mst, minimum spanning tree
---
DSU (disjoint set union) giữ các nhóm rời nhau. Nó làm hai việc: gộp hai nhóm làm một, và cho biết hai phần tử có cùng nhóm không.

## Ý tưởng: mỗi nhóm có một trưởng nhóm

Mỗi người nhớ **cấp trên** của mình. Đi ngược lên mãi sẽ gặp người không có cấp trên, đó là trưởng nhóm. Hai người cùng nhóm khi có chung trưởng nhóm. Muốn gộp hai nhóm thì cho trưởng nhóm này làm cấp trên của trưởng nhóm kia.

Có hai loại lệnh: `1 u v` là gộp nhóm của $u$ và $v$, `2 u v` là hỏi $u$ và $v$ có cùng nhóm không.

```text
Nhập:
5 5
1 1 2
2 1 3
1 3 2
2 1 3
2 1 5

In ra:
NO
YES
NO
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int cap_tren[100005];        // cap_tren[u] = u nghĩa là u là trưởng nhóm
int so_nguoi[100005];        // số người của nhóm, chỉ đúng với trưởng nhóm

int truong_nhom(int u) {
    if (cap_tren[u] == u) {
        return u;
    }
    // Ghi lại luôn trưởng nhóm làm cấp trên, để lần sau khỏi đi vòng
    cap_tren[u] = truong_nhom(cap_tren[u]);
    return cap_tren[u];
}

// Gộp nhóm của u và nhóm của v. Trả về false nếu hai người đã cùng nhóm
bool gop(int u, int v) {
    int a = truong_nhom(u);
    int b = truong_nhom(v);
    if (a == b) {
        return false;
    }
    if (so_nguoi[a] < so_nguoi[b]) {
        swap(a, b);                  // cho a là trưởng của nhóm đông hơn
    }
    cap_tren[b] = a;                 // nhóm ít người nhập vào nhóm đông
    so_nguoi[a] += so_nguoi[b];
    return true;
}

int main() {
    int n, q;
    cin >> n >> q;
    for (int u = 1; u <= n; u++) {   // ban đầu mỗi người là một nhóm
        cap_tren[u] = u;
        so_nguoi[u] = 1;
    }

    for (int lan = 1; lan <= q; lan++) {
        int lenh, u, v;
        cin >> lenh >> u >> v;
        if (lenh == 1) {
            gop(u, v);
        } else if (truong_nhom(u) == truong_nhom(v)) {
            cout << "YES\n";
        } else {
            cout << "NO\n";
        }
    }
    return 0;
}
```

Hai mẹo làm nó nhanh: mỗi lần đi tìm trưởng nhóm thì nối thẳng mọi người trên đường tới trưởng nhóm, và nhóm ít người luôn nhập vào nhóm đông. Nhờ vậy mỗi lệnh coi như $O(1)$.

Hàm `gop` trả về `false` khi hai người đã cùng nhóm. Với đồ thị, điều đó có nghĩa cạnh đang xét tạo thành chu trình.

## Kruskal: nối mọi đỉnh với chi phí ít nhất

Có $n$ thành phố và $m$ con đường có thể xây, mỗi đường một chi phí. Chọn các đường để đi được giữa mọi thành phố với tổng chi phí nhỏ nhất. Không nối hết được thì in $-1$.

Cách làm: xét các con đường từ rẻ đến đắt. Đường nào nối hai nhóm đang rời nhau thì xây, đường nào nối hai nơi đã đi được tới nhau thì bỏ.

```text
Nhập:
4 5
1 2 3
2 3 1
1 3 2
3 4 7
2 4 5

In ra:
8
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct Duong {
    int u, v;
    long long chi_phi;
};

bool re_hon(Duong x, Duong y) {
    return x.chi_phi < y.chi_phi;
}

Duong duong[200005];
int cap_tren[100005];

int truong_nhom(int u) {
    if (cap_tren[u] == u) {
        return u;
    }
    cap_tren[u] = truong_nhom(cap_tren[u]);
    return cap_tren[u];
}

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= m; i++) {
        cin >> duong[i].u >> duong[i].v >> duong[i].chi_phi;
    }

    // Bước 1: xếp đường từ rẻ đến đắt
    sort(duong + 1, duong + m + 1, re_hon);

    // Bước 2: ban đầu mỗi thành phố là một nhóm
    for (int u = 1; u <= n; u++) {
        cap_tren[u] = u;
    }

    // Bước 3: đường nào nối được hai nhóm khác nhau thì xây
    long long tong = 0;
    int da_xay = 0;
    for (int i = 1; i <= m; i++) {
        int a = truong_nhom(duong[i].u);
        int b = truong_nhom(duong[i].v);
        if (a != b) {
            cap_tren[a] = b;             // gộp hai nhóm
            tong += duong[i].chi_phi;
            da_xay++;
        }
    }

    // Nối n thành phố thì cần đúng n - 1 con đường
    if (da_xay == n - 1) {
        cout << tong;
    } else {
        cout << -1;
    }
    return 0;
}
```

Ở ví dụ, ta xây đường 2–3 giá 1, đường 1–3 giá 2, bỏ đường 1–2 vì hai nơi đã thông nhau, rồi xây đường 2–4 giá 5.

Muốn tổng **lớn nhất** thì xếp đường từ đắt đến rẻ.

## Làm ngược thời gian

DSU chỉ gộp được, không tách được. Đề cho lần lượt **xoá** các cạnh và hỏi số nhóm sau mỗi lần? Đọc hết các lệnh, bắt đầu từ trạng thái cuối cùng, rồi đi ngược lại: xoá trở thành thêm.

## Những câu hỏi DSU trả lời được

- Sau mỗi lần nối, còn bao nhiêu nhóm? Bắt đầu từ $n$, mỗi lần `gop` trả về `true` thì trừ $1$.
- Nhóm đông nhất có bao nhiêu người? Nhìn `so_nguoi` của trưởng nhóm sau mỗi lần gộp.
- Đường đi giữa $u$ và $v$ sao cho cạnh dài nhất trên đường là nhỏ nhất? Thêm cạnh theo thứ tự tăng dần, dừng khi $u$ và $v$ vừa chung nhóm.
