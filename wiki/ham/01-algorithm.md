---
title: Thư viện algorithm của C++
topic: C++
summary: Sắp xếp, tìm kiếm, đếm, đảo, xoay. Những hàm thay được cả một vòng lặp.
keywords: sort, stable_sort, unique, reverse, next_permutation, accumulate, nth_element, rotate, max_element, iota, count, fill
---
Các hàm này nhận một đoạn `[đầu, cuối)`: gồm phần tử đầu, **không** gồm phần tử cuối. Với `vector a` thì viết `a.begin(), a.end()`. Với mảng thường đánh số từ $1$ thì viết `a + 1, a + n + 1`.

## Sắp xếp

```cpp
sort(a.begin(), a.end());                       // tăng dần
sort(a.begin(), a.end(), greater<int>());       // giảm dần
stable_sort(p.begin(), p.end(), by_score);      // giữ thứ tự cũ khi bằng nhau
```

Sắp xếp vị trí thay vì sắp xếp giá trị, để biết phần tử vốn đứng ở đâu:

```cpp
vector<int> id(n);
iota(id.begin(), id.end(), 0);                  // 0, 1, 2, ...
sort(id.begin(), id.end(), [&](int i, int j) { return a[i] < a[j]; });
```

Chỉ cần phần tử nhỏ thứ $k$ thì `nth_element` mất $O(n)$:

```cpp
nth_element(a.begin(), a.begin() + k, a.end());  // a[k] đúng chỗ, k đếm từ 0
```

## Tìm trong dãy đã sắp xếp

| Hàm | Trả về |
|---|---|
| `lower_bound(b, e, x)` | Vị trí đầu tiên có giá trị $\ge x$ |
| `upper_bound(b, e, x)` | Vị trí đầu tiên có giá trị $> x$ |
| `binary_search(b, e, x)` | `true` nếu có $x$ |

Trừ đi `a.begin()` để ra chỉ số. Kết quả bằng `a.end()` nghĩa là không có, và không được lấy giá trị ở đó.

## Bỏ phần tử trùng

```cpp
sort(a.begin(), a.end());
a.erase(unique(a.begin(), a.end()), a.end());
```

`unique` chỉ dồn các phần tử khác nhau **đứng cạnh nhau** lên đầu, nên phải sắp xếp trước và phải `erase` phần thừa.

## Lớn nhất, nhỏ nhất, tổng, đếm

```cpp
int biggest = *max_element(a.begin(), a.end());
int where = max_element(a.begin(), a.end()) - a.begin();   // vị trí đầu tiên nếu có nhiều
long long sum = accumulate(a.begin(), a.end(), 0LL);       // nhớ 0LL
int zeros = count(a.begin(), a.end(), 0);
int even = count_if(a.begin(), a.end(), [](int x) { return x % 2 == 0; });
int smallest = min({x, y, z});                             // nhiều số cùng lúc
```

## Thay đổi cả dãy

| Hàm | Việc |
|---|---|
| `reverse(b, e)` | Đảo ngược |
| `rotate(b, b + k, e)` | Đưa phần tử thứ $k$ lên đầu, tức xoay trái $k$ bước |
| `fill(b, e, x)` | Gán tất cả bằng $x$ |
| `swap(x, y)` | Đổi chỗ hai biến, hoặc hai `vector` trong $O(1)$ |
| `partial_sum(b, e, out)` | Tính mảng cộng dồn |
| `next_permutation(b, e)` | Chuyển sang hoán vị kế tiếp, trả về `false` khi đã hết |
| `random_shuffle` | Đã bị bỏ từ C++17, dùng `shuffle(b, e, rng)` |

## Bẫy

- `memset(a, 1, sizeof a)` không gán các số bằng $1$, vì nó gán từng byte. Chỉ dùng `memset` với $0$ và $-1$, còn lại dùng `fill`.
- Hàm so sánh phải trả về `false` khi hai phần tử bằng nhau. Dùng `<`, không dùng `<=`.
- `max(a, b)` cần hai tham số cùng kiểu. `max(x, 0)` với `x` kiểu `long long` không dịch được, viết `max(x, 0LL)`.
