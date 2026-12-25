---
title: Python: hàm và thư viện nên nhớ
topic: Python
summary: Những công cụ giúp bài Python ngắn hơn nhiều, và cách để nó chạy kịp giờ.
keywords: python, pypy, sorted, counter, defaultdict, heapq, bisect, itertools, deque, lru_cache, list comprehension
---
## Hàm có sẵn

```python
a = [5, 2, 9, 2]
print(sorted(a), sorted(a, reverse=True))      # không đổi a
print(max(a), min(a), sum(a), len(set(a)))
print(a[::-1], a[1:3], a[-1])                  # đảo, cắt, phần tử cuối

people = [("An", 9), ("Bình", 7), ("Chi", 9)]
people.sort(key=lambda p: (-p[1], p[0]))       # điểm giảm dần, rồi tên tăng dần

for i, x in enumerate(a, start=1):             # vừa có số thứ tự vừa có giá trị
    pass
for x, y in zip(a, a[1:]):                     # các cặp kề nhau
    pass

print(all(x > 0 for x in a), any(x > 8 for x in a))
print(divmod(17, 5), pow(3, 10**18, 10**9 + 7), abs(-4))
print(bin(10), int("1010", 2), ord("a"), chr(98))
```

`pow(a, b, m)` tính [luỹ thừa nhanh](/wiki/luy-thua-nhanh/) có lấy dư. Từ Python 3.8, `pow(a, -1, m)` cho nghịch đảo.

## collections

```python
from collections import Counter, defaultdict, deque

cnt = Counter("banana")
print(cnt["a"], cnt["z"], cnt.most_common(1))  # 3 0 [('a', 3)]

groups = defaultdict(list)                     # khoá mới tự có danh sách rỗng
for word in ["ong", "an", "oai"]:
    groups[word[0]].append(word)

q = deque([1, 2, 3])
q.append(4)
q.popleft()                                    # O(1), còn a.pop(0) của list là O(n)
```

## heapq, bisect

```python
import heapq
from bisect import bisect_left, bisect_right

h = []
for x in [5, 1, 4]:
    heapq.heappush(h, x)
print(heapq.heappop(h))                        # 1: luôn lấy số nhỏ nhất

a = [1, 3, 3, 7]
print(bisect_left(a, 3), bisect_right(a, 3))   # 1 3, giống lower_bound và upper_bound
```

Cần lấy số lớn nhất thì đưa vào `-x`.

## itertools, math, functools

```python
from functools import lru_cache
from itertools import accumulate, combinations, permutations, product
from math import comb, gcd, isqrt

print(list(accumulate([1, 2, 3])))             # [1, 3, 6]: mảng cộng dồn
print(list(combinations([1, 2, 3], 2)))        # mọi cách chọn 2 phần tử
print(len(list(permutations(range(4)))))       # 24 hoán vị
print(list(product([0, 1], repeat=2)))         # mọi dãy 0/1 dài 2
print(gcd(12, 18), comb(5, 2), isqrt(17))      # 6 10 4


@lru_cache(maxsize=None)                       # đệ quy có nhớ, chỉ thêm một dòng
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)


print(fib(80))
```

## Bẫy

- `[[0] * m] * n` tạo ra $n$ hàng **cùng là một** hàng. Sửa một ô là đổi cả cột. Viết `[[0] * m for _ in range(n)]`.
- `b = a` không chép danh sách. Viết `b = a[:]`.
- `x in danh_sach` mất $O(n)$. Kiểm tra nhiều lần thì đổi sang `set`.
- `/` luôn ra số thực, và sai với số lớn. Chia nguyên dùng `//`.
- Xâu không sửa được từng ký tự. Đổi sang `list(s)`, sửa, rồi `"".join(...)`.

## Đệ quy sâu

Python dừng ở khoảng 1000 tầng. Nới giới hạn bằng một dòng ở đầu chương trình:

```python
import sys

sys.setrecursionlimit(1 << 20)


def depth(n):
    return 0 if n == 0 else 1 + depth(n - 1)


print(depth(50000))
```

Trên FMath, **Python 3** chạy được đoạn trên, còn **PyPy** thì hết ngăn xếp. Mẹo tạo `threading.Thread` với ngăn xếp lớn hay thấy trên mạng cũng không dùng được ở đây, vì máy chấm không cho tạo luồng.

Cần sâu hơn nữa, hoặc muốn nộp bằng PyPy, thì thay đệ quy bằng vòng lặp và tự giữ ngăn xếp:

```python
def visit(start, adj):
    seen = [False] * len(adj)
    seen[start] = True
    stack, order = [start], []
    while stack:
        u = stack.pop()
        order.append(u)
        for v in adj[u]:
            if not seen[v]:
                seen[v] = True
                stack.append(v)
    return order


print(visit(0, [[1, 2], [0, 3], [0], [1]]))
```

## Cho kịp giờ

1. Đọc và ghi một lần, xem [đọc ghi nhanh](/wiki/doc-ghi-du-lieu/).
2. Đặt code trong hàm, không để ngoài.
3. Thay vòng lặp bằng hàm có sẵn: `sum`, `max`, `sorted`, `Counter` chạy bằng C.
4. Nộp bằng **PyPy** khi bài có nhiều vòng lặp số học, thường nhanh hơn nhiều lần.
