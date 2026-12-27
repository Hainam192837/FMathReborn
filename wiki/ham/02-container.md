---
title: Chọn cấu trúc dữ liệu có sẵn của C++
topic: C++
summary: vector, set, map, queue, priority_queue: mỗi thứ làm gì, mất bao lâu, và những bẫy hay gặp.
keywords: stl, vector, set, map, multiset, unordered_map, deque, stack, queue, priority_queue, pair, bitset, pb_ds, ordered set
problems: maptudien1 thithu10ls probl2lvlb
---
## Chọn cái nào

| Cần | Dùng | Mỗi thao tác |
|---|---|---|
| Dãy, thêm ở cuối, lấy theo chỉ số | `vector` | $O(1)$ |
| Thêm và lấy ở cả hai đầu | `deque` | $O(1)$ |
| Vào sau ra trước, ngoặc đúng | `stack` | $O(1)$ |
| Vào trước ra trước, BFS | `queue` | $O(1)$ |
| Luôn lấy phần tử lớn nhất | `priority_queue` | $O(\log n)$ |
| Tập không trùng, luôn có thứ tự | `set` | $O(\log n)$ |
| Như trên nhưng cho trùng | `multiset` | $O(\log n)$ |
| Đếm hoặc tra theo khoá | `map` | $O(\log n)$ |
| Tra theo khoá, không cần thứ tự | `unordered_map` | thường $O(1)$ |

## vector: mảng dài ra được

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    vector<int> a;               // ban đầu rỗng
    a.push_back(5);              // thêm vào cuối: 5
    a.push_back(8);              // 5 8
    a.push_back(3);              // 5 8 3
    a.pop_back();                // bỏ số cuối: 5 8

    cout << a.size() << "\n";    // 2: có hai số
    cout << a[0] << "\n";        // 5: vector đánh số từ 0
    cout << a.back() << "\n";    // 8: số cuối

    for (int x : a) {            // duyệt từng số
        cout << x << " ";        // 5 8
    }
    return 0;
}
```

Các cách tạo `vector` có sẵn phần tử:

```cpp
vector<int> b(n);                             // n số 0
vector<int> c(n, 7);                          // n số 7
vector<vector<int>> bang(n, vector<int>(m));  // bảng n hàng, m cột, toàn số 0
```

## stack và queue: xếp chồng và xếp hàng

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    stack<int> chong;                 // như chồng đĩa: đặt lên trên, lấy từ trên
    chong.push(1);
    chong.push(2);
    chong.push(3);
    cout << chong.top() << "\n";      // 3: cái đặt sau cùng
    chong.pop();                      // bỏ cái trên cùng
    cout << chong.top() << "\n";      // 2

    queue<int> hang;                  // như xếp hàng: ai đến trước ra trước
    hang.push(1);
    hang.push(2);
    hang.push(3);
    cout << hang.front() << "\n";     // 1: người đến đầu tiên
    hang.pop();                       // người đứng đầu ra khỏi hàng
    cout << hang.front() << "\n";     // 2
    return 0;
}
```

`pop` chỉ bỏ đi, không trả về giá trị. Muốn dùng giá trị thì lấy `top` hoặc `front` trước rồi mới `pop`.

## set: tập hợp không trùng, luôn có thứ tự

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    set<int> s;
    s.insert(5);
    s.insert(1);
    s.insert(3);
    s.insert(3);                      // đã có 3 rồi, không thêm nữa

    for (int x : s) {
        cout << x << " ";             // 1 3 5: tự xếp tăng dần
    }
    cout << "\n";

    cout << s.count(3) << "\n";       // 1: có số 3 (không có thì ra 0)
    cout << *s.begin() << "\n";       // 1: số nhỏ nhất
    cout << *s.rbegin() << "\n";      // 5: số lớn nhất

    auto it = s.lower_bound(2);       // vị trí của số nhỏ nhất mà >= 2
    if (it != s.end()) {              // s.end() nghĩa là không có số nào như vậy
        cout << *it << "\n";          // 3
    }

    s.erase(1);                       // xoá số 1
    cout << s.size() << "\n";         // 2: còn 3 và 5
    return 0;
}
```

`it` là một **vị trí** trong tập, viết `*it` để lấy giá trị ở đó.

`multiset` dùng giống `set` nhưng giữ cả các số trùng. Cẩn thận: `ms.erase(x)` xoá **mọi** số bằng `x`. Muốn xoá một số thôi thì tìm vị trí của nó rồi xoá theo vị trí:

```cpp
auto it = ms.find(x);
if (it != ms.end()) {
    ms.erase(it);
}
```

## map: tra theo khoá

`map` giống một mảng, nhưng chỉ số là gì cũng được, kể cả xâu. Ví dụ đếm số lần xuất hiện của mỗi từ:

```text
Nhập:
cam tao cam le tao cam

In ra:
cam 3
le 1
tao 2
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    map<string, int> so_lan;          // khoá là một từ, giá trị là số lần gặp
    string tu;
    while (cin >> tu) {
        so_lan[tu]++;                 // từ mới thì tự bắt đầu từ 0
    }

    for (auto cap : so_lan) {         // duyệt theo thứ tự từ điển của khoá
        cout << cap.first << " " << cap.second << "\n";
    }
    return 0;
}
```

`cap.first` là khoá, `cap.second` là giá trị.

Chỉ đọc `so_lan["xoai"]` thôi cũng **tạo ra** khoá đó với giá trị $0$. Muốn biết có khoá hay không thì viết `so_lan.count("xoai")`.

`unordered_map` nhanh hơn nhưng có thể bị cố tình phá trong các kỳ thi có hack. Không chắc thì dùng `map`.

## priority_queue: luôn lấy số lớn nhất

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    priority_queue<int> lon_truoc;           // số lớn nhất luôn ở trên cùng
    lon_truoc.push(3);
    lon_truoc.push(9);
    lon_truoc.push(5);
    cout << lon_truoc.top() << "\n";         // 9
    lon_truoc.pop();
    cout << lon_truoc.top() << "\n";         // 5

    // Muốn lấy số nhỏ nhất thì khai báo dài hơn
    priority_queue<int, vector<int>, greater<int>> nho_truoc;
    nho_truoc.push(3);
    nho_truoc.push(9);
    nho_truoc.push(5);
    cout << nho_truoc.top() << "\n";         // 3
    return 0;
}
```

Không nhớ nổi cách khai báo thứ hai thì dùng `multiset` và lấy `*s.begin()`, chậm hơn một chút nhưng dễ nhớ.

## pair: hai giá trị đi cùng nhau

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    vector<pair<int, string>> ban;       // mỗi phần tử gồm điểm và tên
    ban.push_back({9, "Chi"});
    ban.push_back({7, "An"});
    ban.push_back({9, "Binh"});

    sort(ban.begin(), ban.end());        // so điểm trước, bằng nhau mới so tên
    for (auto b : ban) {
        cout << b.first << " " << b.second << "\n";
    }
    return 0;
}
```

Kết quả là An 7 điểm, rồi Binh, rồi Chi. Nếu tự viết `struct` mà muốn cho vào `set` thì phải định nghĩa thêm phép so sánh `<` cho nó, còn `pair` thì có sẵn.

## Hỏi thứ hạng trong tập hợp

g++ có sẵn một loại `set` trả lời được "có bao nhiêu số nhỏ hơn $x$" và "số nhỏ thứ $k$ là số nào", đều trong $O(\log n)$. Phần khai báo dài, cứ chép nguyên:

```cpp
#include <bits/stdc++.h>
#include <ext/pb_ds/assoc_container.hpp>
#include <ext/pb_ds/tree_policy.hpp>
using namespace std;
using namespace __gnu_pbds;

typedef tree<int, null_type, less<int>, rb_tree_tag,
             tree_order_statistics_node_update> TapHop;

int main() {
    TapHop s;
    s.insert(10);
    s.insert(30);
    s.insert(20);
    cout << s.order_of_key(25) << "\n";     // 2: có hai số nhỏ hơn 25
    cout << *s.find_by_order(0) << "\n";    // 10: số nhỏ nhất, đếm từ 0
    cout << *s.find_by_order(2) << "\n";    // 30: số nhỏ thứ ba
    return 0;
}
```

Nó không chứa phần tử trùng. Cần trùng thì lưu `pair<int, int>` gồm giá trị và số thứ tự.

## Bẫy chung

- Đang duyệt mà thêm hoặc xoá phần tử thì vị trí đang giữ có thể hỏng. Xoá trong `set` khi duyệt thì viết `it = s.erase(it)`.
- `front()`, `back()`, `top()` khi rỗng làm chương trình chết. Kiểm tra `empty()` trước.
- `size()` không có số âm: `a.size() - 1` khi rỗng là một số khổng lồ.
