---
title: Sắp xếp tô pô
topic: Đồ thị
summary: Xếp thứ tự công việc khi việc này phải xong trước việc kia, và quy hoạch động trên thứ tự đó.
keywords: topological sort, topo, dag, kahn, do thi co huong, chu trinh
---
Có các ràng buộc "việc $u$ phải làm trước việc $v$". Vẽ mỗi ràng buộc thành một cạnh $u \to v$. Cần một thứ tự mà mọi cạnh đều đi từ trước ra sau. Thứ tự đó tồn tại khi và chỉ khi đồ thị không có chu trình.

## Thuật toán Kahn

Việc nào không còn phải chờ ai thì làm được ngay. Làm xong thì gạch nó đi, và những việc khác bớt được một thứ phải chờ.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n, m;
    cin >> n >> m;
    vector<vector<int>> adj(n + 1);
    vector<int> waiting(n + 1);  // số việc phải xong trước
    while (m--) {
        int u, v;
        cin >> u >> v;
        adj[u].push_back(v);
        waiting[v]++;
    }

    queue<int> q;
    for (int u = 1; u <= n; u++)
        if (waiting[u] == 0) q.push(u);

    vector<int> order;
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        order.push_back(u);
        for (int v : adj[u])
            if (--waiting[v] == 0) q.push(v);
    }

    if ((int)order.size() < n) cout << -1;  // có chu trình
    else for (int u : order) cout << u << ' ';
}
```

Mất $O(n + m)$. Đề yêu cầu thứ tự **từ điển nhỏ nhất** thì thay `queue` bằng `priority_queue` lấy số nhỏ nhất.

## Quy hoạch động trên thứ tự tô pô

Khi đã có thứ tự, mỗi đỉnh chỉ phụ thuộc vào các đỉnh đứng trước nó. Đường đi dài nhất trên đồ thị có hướng không chu trình:

```cpp
vector<int> longest(n + 1);
for (int u : order)
    for (int v : adj[u])
        longest[v] = max(longest[v], longest[u] + 1);
int answer = *max_element(longest.begin(), longest.end());
```

Nếu mỗi việc mất $t_u$ ngày và làm được nhiều việc cùng lúc, thời điểm xong việc $v$ là $t_v$ cộng với thời điểm xong muộn nhất trong các việc đứng trước nó. Vẫn là vòng lặp trên.

Đếm số đường đi từ $s$ đến $t$ cũng vậy: `ways[s] = 1`, rồi `ways[v] += ways[u]` theo thứ tự tô pô, nhớ lấy dư nếu đề yêu cầu.

## Nhận ra bài tô pô

- Môn học tiên quyết, thứ tự mặc quần áo, thứ tự biên dịch các file.
- Biết kết quả của vài cặp so sánh, hỏi có xếp hạng được không. Thứ tự là **duy nhất** khi hàng đợi không bao giờ có quá một phần tử.
- Đề đảm bảo "không có chu trình": đó là lời mời dùng quy hoạch động.
