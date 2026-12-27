---
title: Python: hàm và thư viện nên nhớ
topic: Python
summary: Những công cụ giúp bài Python ngắn hơn nhiều, và cách để nó chạy kịp giờ.
keywords: python, pypy, sorted, counter, defaultdict, heapq, bisect, itertools, deque, lru_cache, list comprehension
---
Mỗi dòng `print` dưới đây có ghi kết quả ở bên phải.

## Làm việc với danh sách

```python
a = [5, 2, 9, 2]

print(sorted(a))                 # [2, 2, 5, 9]: bản sao đã sắp xếp, a vẫn như cũ
print(sorted(a, reverse=True))   # [9, 5, 2, 2]: giảm dần
print(max(a), min(a), sum(a))    # 9 2 18
print(len(a), len(set(a)))       # 4 3: có 4 số, trong đó 3 giá trị khác nhau

print(a[-1])                     # 2: phần tử cuối
print(a[1:3])                    # [2, 9]: từ vị trí 1 đến trước vị trí 3
print(a[::-1])                   # [2, 9, 2, 5]: viết ngược

binh_phuong = [x * x for x in a]
print(binh_phuong)               # [25, 4, 81, 4]
so_chan = [x for x in a if x % 2 == 0]
print(so_chan)                   # [2, 2]
```

Sắp xếp theo tiêu chí riêng: viết một hàm cho biết phải so theo cái gì. Ví dụ điểm giảm dần, cùng điểm thì tên tăng dần:

```python
def tieu_chi(ban):
    ten, diem = ban
    return (-diem, ten)          # so điểm trước, dấu trừ để điểm cao lên đầu


lop = [("Chi", 9), ("An", 7), ("Bình", 9)]
lop.sort(key=tieu_chi)
print(lop)                       # [('Bình', 9), ('Chi', 9), ('An', 7)]
```

## Vòng lặp gọn hơn

```python
ten = ["An", "Bình", "Chi"]
diem = [7, 9, 8]

for i, t in enumerate(ten, start=1):    # vừa có số thứ tự vừa có giá trị
    print(i, t)                         # 1 An, rồi 2 Bình, rồi 3 Chi

for t, d in zip(ten, diem):             # đi song song hai danh sách
    print(t, d)                         # An 7, rồi Bình 9, rồi Chi 8

print(all(d >= 5 for d in diem))        # True: mọi điểm đều từ 5 trở lên
print(any(d == 10 for d in diem))       # False: không có điểm 10 nào
```

## Hàm số học

```python
from math import comb, gcd, isqrt

print(divmod(17, 5))             # (3, 2): thương và số dư
print(pow(3, 13, 1000))          # 323: 3 mũ 13, chia lấy dư cho 1000
print(gcd(12, 18))               # 6: ước chung lớn nhất
print(isqrt(17))                 # 4: phần nguyên của căn bậc hai
print(comb(5, 2))                # 10: số cách chọn 2 trong 5

print(bin(10))                   # 0b1010: đổi sang nhị phân
print(int("1010", 2))            # 10: đọc số nhị phân
print(ord("a"), chr(98))         # 97 b: ký tự thành mã, mã thành ký tự
```

`pow(a, b, m)` là [luỹ thừa nhanh](/wiki/luy-thua-nhanh/), số mũ lớn mấy cũng được. Từ Python 3.8, `pow(a, -1, m)` cho nghịch đảo.

## Đếm và gom nhóm

```python
from collections import Counter, defaultdict

so_lan = Counter("banana")
print(so_lan["a"])               # 3
print(so_lan["z"])               # 0: không có thì là 0, không báo lỗi
print(so_lan.most_common(1))     # [('a', 3)]: thứ xuất hiện nhiều nhất

# Gom các từ theo chữ cái đầu. Khoá mới thì tự có một danh sách rỗng
nhom = defaultdict(list)
for tu in ["ong", "an", "oai"]:
    nhom[tu[0]].append(tu)
print(nhom["o"])                 # ['ong', 'oai']
```

## Hàng đợi, và lấy số nhỏ nhất

```python
import heapq
from collections import deque

hang = deque([1, 2, 3])
hang.append(4)                   # thêm vào cuối
print(hang.popleft())            # 1: lấy ở đầu, rất nhanh
# Đừng dùng a.pop(0) của danh sách thường: nó dồn lại cả danh sách

dong = []
for x in [5, 1, 4]:
    heapq.heappush(dong, x)
print(heapq.heappop(dong))       # 1: luôn lấy ra số nhỏ nhất
print(heapq.heappop(dong))       # 4
```

Cần lấy số **lớn** nhất thì đưa vào `-x`, lấy ra rồi đổi dấu lại.

## Tìm trong danh sách đã sắp xếp

```python
from bisect import bisect_left, bisect_right

a = [1, 3, 3, 7]
print(bisect_left(a, 3))                         # 1: vị trí đầu tiên có số >= 3
print(bisect_right(a, 3))                        # 3: vị trí đầu tiên có số > 3
print(bisect_right(a, 3) - bisect_left(a, 3))    # 2: có hai số 3
```

## Liệt kê và cộng dồn

```python
from itertools import accumulate, combinations, permutations, product

print(list(accumulate([1, 2, 3])))      # [1, 3, 6]: mảng cộng dồn

for cap in combinations([1, 2, 3], 2):  # mọi cách chọn 2 số
    print(cap)                          # (1, 2), rồi (1, 3), rồi (2, 3)

print(len(list(permutations([1, 2, 3, 4]))))    # 24: số cách xếp thứ tự 4 số
print(len(list(product([0, 1], repeat=3))))     # 8: số dãy gồm 3 chữ số 0 hoặc 1
```

## Đệ quy có nhớ

Thêm một dòng `@lru_cache` là hàm tự ghi nhớ các kết quả đã tính, xem [quy hoạch động](/wiki/quy-hoach-dong/):

```python
from functools import lru_cache


@lru_cache(maxsize=None)
def fibonacci(n):
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


print(fibonacci(80))             # 23416728348467685
```

## Bẫy

- `[[0] * m] * n` tạo ra $n$ hàng **cùng là một** hàng. Sửa một ô là đổi cả cột. Viết `[[0] * m for i in range(n)]`.
- `b = a` không chép danh sách, hai tên cùng chỉ một thứ. Viết `b = a[:]`.
- `x in danh_sach` phải xem từng phần tử. Kiểm tra nhiều lần thì đổi danh sách sang `set`.
- `/` luôn ra số thực, và sai với số lớn. Chia nguyên dùng `//`.
- Xâu không sửa được từng ký tự. Đổi sang `list(s)`, sửa, rồi `"".join(...)`.

## Đệ quy sâu

Python dừng ở khoảng 1000 tầng. Nới giới hạn ở đầu chương trình:

```python
import sys

sys.setrecursionlimit(1000000)


def do_sau(n):
    if n == 0:
        return 0
    return 1 + do_sau(n - 1)


print(do_sau(50000))             # 50000
```

Trên FMath, **Python 3** chạy được đoạn trên, còn **PyPy** thì hết ngăn xếp. Mẹo tạo `threading.Thread` với ngăn xếp lớn hay thấy trên mạng cũng không dùng được ở đây, vì máy chấm không cho tạo luồng.

Cần sâu hơn nữa, hoặc muốn nộp bằng PyPy, thì thay đệ quy bằng vòng lặp và tự giữ danh sách những đỉnh phải đi tiếp:

```python
def tham_het(xuat_phat, ke):
    """Trả về các đỉnh tới được. ke[u] là danh sách đỉnh nối với u."""
    da_tham = [False] * len(ke)
    da_tham[xuat_phat] = True
    can_di = [xuat_phat]         # những đỉnh đã tới, còn phải đi tiếp từ đó
    thu_tu = []
    while can_di:
        u = can_di.pop()         # lấy đỉnh cuối danh sách
        thu_tu.append(u)
        for v in ke[u]:
            if not da_tham[v]:
                da_tham[v] = True
                can_di.append(v)
    return thu_tu


ke = [[1, 2], [0, 3], [0], [1]]
print(tham_het(0, ke))           # [0, 2, 1, 3]
```

## Cho kịp giờ

1. Đọc và ghi một lần, xem [đọc ghi nhanh](/wiki/doc-ghi-du-lieu/).
2. Đặt code trong hàm, không để ngoài.
3. Thay vòng lặp bằng hàm có sẵn: `sum`, `max`, `sorted`, `Counter` chạy bằng C.
4. Nộp bằng **PyPy** khi bài có nhiều vòng lặp số học, thường nhanh hơn nhiều lần.
