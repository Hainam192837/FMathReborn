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

## vector

```cpp
vector<int> a(n);                              // n số 0
vector<int> b(n, 7);                           // n số 7
vector<vector<int>> g(n, vector<int>(m));      // bảng n hàng, m cột
a.push_back(5);
a.pop_back();
a.insert(a.begin() + 2, 9);                    // O(n)
a.assign(n, 0);                                // đặt lại toàn bộ
```

## set và multiset

```cpp
set<int> s = {5, 1, 3};
s.insert(4);
s.erase(1);
bool has = s.count(3);
int smallest = *s.begin(), biggest = *s.rbegin();

auto it = s.lower_bound(4);                    // phần tử nhỏ nhất >= 4
if (it != s.end()) cout << *it << '\n';
if (it != s.begin()) cout << *prev(it) << '\n';  // phần tử lớn nhất < 4
```

Với `multiset`, `erase(x)` xoá **mọi** phần tử bằng $x$. Muốn xoá một thôi thì xoá theo vị trí:

```cpp
auto it = ms.find(x);
if (it != ms.end()) ms.erase(it);
```

## map

```cpp
map<string, int> cnt;
string w;
while (cin >> w) cnt[w]++;
for (auto &p : cnt) cout << p.first << ' ' << p.second << '\n';  // theo thứ tự từ điển
```

Chỉ đọc `cnt[x]` thôi cũng **tạo ra** khoá $x$ với giá trị $0$. Kiểm tra có hay không thì dùng `cnt.count(x)` hoặc `cnt.find(x)`.

`unordered_map` nhanh hơn nhưng có thể bị cố tình phá trong các kỳ thi có hack. Không chắc thì dùng `map`.

## priority_queue

```cpp
priority_queue<int> big;                                        // lấy số lớn nhất
priority_queue<int, vector<int>, greater<int>> small;           // lấy số nhỏ nhất
big.push(3);
cout << big.top();
big.pop();                                                      // pop không trả về gì
```

Cách ngắn hơn cho số nhỏ nhất: đưa vào `-x` rồi đổi dấu khi lấy ra.

## pair và so sánh

`pair` và `tuple` so sánh phần tử đầu trước, bằng nhau mới xét phần tử sau. Nhờ vậy `sort` một `vector<pair<int, int>>` là sắp theo `first`, rồi `second`. Tự viết `struct` mà muốn cho vào `set` thì phải định nghĩa `operator<`.

## Hỏi thứ hạng: ordered set

g++ có sẵn một loại `set` trả lời được "có bao nhiêu số nhỏ hơn $x$" và "số thứ $k$ là số nào", đều trong $O(\log n)$.

```cpp
#include <bits/stdc++.h>
#include <ext/pb_ds/assoc_container.hpp>
#include <ext/pb_ds/tree_policy.hpp>
using namespace std;
using namespace __gnu_pbds;

typedef tree<int, null_type, less<int>, rb_tree_tag, tree_order_statistics_node_update> ordered_set;

int main() {
    ordered_set s;
    for (int x : {10, 30, 20}) s.insert(x);
    cout << s.order_of_key(25) << '\n';    // 2: có hai số nhỏ hơn 25
    cout << *s.find_by_order(0) << '\n';   // 10: số nhỏ nhất, đếm từ 0
}
```

Nó không chứa phần tử trùng. Cần trùng thì lưu `pair<int, int>` gồm giá trị và số thứ tự.

## Bẫy chung

- Đang duyệt mà thêm hoặc xoá phần tử thì vị trí đang giữ có thể hỏng. Xoá trong `set` khi duyệt: `it = s.erase(it)`.
- `front()`, `back()`, `top()` khi rỗng làm chương trình chết. Kiểm tra `empty()` trước.
- `size()` không có số âm: `a.size() - 1` khi rỗng là một số khổng lồ.
