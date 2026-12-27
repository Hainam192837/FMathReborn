---
title: Sắp xếp tô pô
topic: Đồ thị
summary: Xếp thứ tự công việc khi việc này phải xong trước việc kia, và quy hoạch động trên thứ tự đó.
keywords: topological sort, topo, dag, kahn, do thi co huong, chu trinh
---
Có các ràng buộc "việc $u$ phải làm trước việc $v$". Vẽ mỗi ràng buộc thành một mũi tên $u \to v$. Cần xếp các việc theo một thứ tự mà mọi mũi tên đều đi từ trước ra sau. Thứ tự đó tồn tại khi và chỉ khi các mũi tên không tạo thành vòng tròn.

## Thuật toán Kahn

Việc nào không phải chờ ai thì làm được ngay. Làm xong một việc thì những việc đứng sau nó bớt được một thứ phải chờ.

```text
Nhập:
5 5
1 2
1 3
2 4
3 4
4 5

In ra:
1 2 3 4 5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> viec_sau[100005];     // viec_sau[u] = các việc phải chờ u
int con_cho[100005];              // con_cho[v] = v còn phải chờ mấy việc nữa

int main() {
    int n, m;
    cin >> n >> m;
    for (int i = 1; i <= m; i++) {
        int u, v;
        cin >> u >> v;            // u phải làm trước v
        viec_sau[u].push_back(v);
        con_cho[v]++;
    }

    // Những việc không phải chờ ai thì sẵn sàng ngay từ đầu
    queue<int> san_sang;
    for (int u = 1; u <= n; u++) {
        if (con_cho[u] == 0) {
            san_sang.push(u);
        }
    }

    vector<int> thu_tu;
    while (!san_sang.empty()) {
        int u = san_sang.front();
        san_sang.pop();
        thu_tu.push_back(u);              // làm việc u

        for (int v : viec_sau[u]) {
            con_cho[v]--;                 // v bớt được một việc phải chờ
            if (con_cho[v] == 0) {
                san_sang.push(v);         // không còn chờ ai nữa
            }
        }
    }

    if ((int)thu_tu.size() < n) {
        cout << -1;                       // có việc chờ nhau thành vòng tròn
    } else {
        for (int u : thu_tu) {
            cout << u << " ";
        }
    }
    return 0;
}
```

Mất $O(n + m)$. Đề yêu cầu thứ tự **từ điển nhỏ nhất** thì mỗi lần phải lấy việc có số nhỏ nhất trong các việc đang sẵn sàng: thay `queue` bằng `set`, lấy ra phần tử đầu tiên.

## Tính theo thứ tự tô pô

Khi đã có thứ tự, mỗi việc chỉ phụ thuộc vào các việc đứng trước nó, nên tính lần lượt từ đầu là được.

Ví dụ: việc thứ $i$ mất `ngay[i]` ngày, làm được nhiều việc cùng lúc. Hỏi ít nhất bao nhiêu ngày thì xong hết? Đề đảm bảo không có vòng tròn.

```text
Nhập:
4 4
3 2 4 1
1 2
1 3
2 4
3 4

In ra:
8
```

Việc 1 xong ngày 3. Việc 2 xong ngày 5, việc 3 xong ngày 7. Việc 4 phải chờ cả hai nên bắt đầu sau ngày 7 và xong ngày 8.

```cpp
#include <bits/stdc++.h>
using namespace std;

vector<int> viec_sau[100005];
int con_cho[100005];
long long ngay[100005];           // ngay[u] = việc u mất mấy ngày
long long bat_dau[100005];        // bat_dau[u] = hết ngày này mới làm được u

int main() {
    int n, m;
    cin >> n >> m;
    for (int u = 1; u <= n; u++) {
        cin >> ngay[u];
    }
    for (int i = 1; i <= m; i++) {
        int u, v;
        cin >> u >> v;
        viec_sau[u].push_back(v);
        con_cho[v]++;
    }

    queue<int> san_sang;
    for (int u = 1; u <= n; u++) {
        if (con_cho[u] == 0) {
            san_sang.push(u);
        }
    }

    long long dap_an = 0;
    while (!san_sang.empty()) {
        int u = san_sang.front();
        san_sang.pop();

        long long xong = bat_dau[u] + ngay[u];       // ngày làm xong việc u
        dap_an = max(dap_an, xong);

        for (int v : viec_sau[u]) {
            bat_dau[v] = max(bat_dau[v], xong);      // chờ việc xong muộn nhất
            con_cho[v]--;
            if (con_cho[v] == 0) {
                san_sang.push(v);
            }
        }
    }
    cout << dap_an;
    return 0;
}
```

Đếm số đường đi từ $s$ đến $t$ cũng vậy: cho `so_duong[s] = 1`, rồi khi lấy ra `u` thì cộng `so_duong[u]` vào `so_duong[v]` của mọi việc đứng sau. Nhớ lấy dư nếu đề yêu cầu.

## Nhận ra bài tô pô

- Môn học tiên quyết, thứ tự mặc quần áo, thứ tự biên dịch các file.
- Biết kết quả của vài cặp so sánh, hỏi có xếp hạng được không. Thứ tự là **duy nhất** khi lúc nào cũng chỉ có đúng một việc sẵn sàng.
- Đề đảm bảo "không có chu trình": đó là lời mời dùng quy hoạch động.
