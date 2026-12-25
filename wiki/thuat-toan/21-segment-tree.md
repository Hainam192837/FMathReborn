---
title: Segment tree
topic: Cấu trúc dữ liệu
summary: Hỏi tổng, nhỏ nhất, lớn nhất trên đoạn bất kỳ và sửa cả đoạn, đều trong O(log n).
keywords: segment tree, cay phan doan, lazy propagation, cap nhat doan, rmq
---
Chia dãy làm đôi, mỗi nửa lại chia đôi, cho tới từng phần tử. Mỗi nút giữ kết quả của đoạn nó quản lý. Một đoạn bất kỳ ghép được từ $O(\log n)$ nút.

## Sửa một phần tử, hỏi nhỏ nhất trên đoạn

Bản không đệ quy, ngắn và nhanh. Lá của phần tử $i$ (đánh số từ $0$) là nút $n + i$, cha của nút $p$ là $p / 2$.

```cpp
struct MinTree {
    int n;
    vector<int> t;

    MinTree(const vector<int> &a) : n(a.size()), t(2 * a.size()) {
        for (int i = 0; i < n; i++) t[n + i] = a[i];
        for (int i = n - 1; i > 0; i--) t[i] = min(t[2 * i], t[2 * i + 1]);
    }

    void set(int i, int x) {
        for (t[i += n] = x; i > 1; i /= 2) t[i / 2] = min(t[i], t[i ^ 1]);
    }

    int query(int l, int r) {  // nhỏ nhất trong a[l..r]
        int result = INT_MAX;
        for (l += n, r += n + 1; l < r; l /= 2, r /= 2) {
            if (l & 1) result = min(result, t[l++]);
            if (r & 1) result = min(result, t[--r]);
        }
        return result;
    }
};
```

Đổi `min` thành `max`, `+`, `gcd` là có cây khác. Nhớ đổi luôn giá trị khởi đầu của `result`: tổng thì bắt đầu từ $0$, lớn nhất thì từ `INT_MIN`.

## Cộng cả đoạn, hỏi tổng cả đoạn

Cộng vào một đoạn dài mà sửa từng lá thì quá chậm. Thay vào đó, ghi nợ ở nút lớn: "cả đoạn này còn được cộng thêm $x$". Chỉ khi cần đi sâu xuống mới chia nợ cho hai con. Kỹ thuật này gọi là **lazy propagation**.

```cpp
struct SumTree {
    int n;
    vector<long long> sum, debt;

    SumTree(int n) : n(n), sum(4 * n), debt(4 * n) {}

    void apply(int p, int l, int r, long long x) {
        sum[p] += x * (r - l + 1);
        debt[p] += x;
    }

    void push(int p, int l, int r) {
        int m = (l + r) / 2;
        apply(2 * p, l, m, debt[p]);
        apply(2 * p + 1, m + 1, r, debt[p]);
        debt[p] = 0;
    }

    void add(int a, int b, long long x) { add(1, 1, n, a, b, x); }
    long long query(int a, int b) { return query(1, 1, n, a, b); }

private:
    void add(int p, int l, int r, int a, int b, long long x) {
        if (b < l || r < a) return;
        if (a <= l && r <= b) {
            apply(p, l, r, x);
            return;
        }
        push(p, l, r);
        int m = (l + r) / 2;
        add(2 * p, l, m, a, b, x);
        add(2 * p + 1, m + 1, r, a, b, x);
        sum[p] = sum[2 * p] + sum[2 * p + 1];
    }

    long long query(int p, int l, int r, int a, int b) {
        if (b < l || r < a) return 0;
        if (a <= l && r <= b) return sum[p];
        push(p, l, r);
        int m = (l + r) / 2;
        return query(2 * p, l, m, a, b) + query(2 * p + 1, m + 1, r, a, b);
    }
};
```

Cây này đánh số phần tử từ $1$ đến $n$ và cần $4n$ ô.

## Tự thiết kế một nút

Hãy hỏi: biết kết quả của nửa trái và nửa phải, có ghép được kết quả cả đoạn không? Không ghép được thì lưu thêm thông tin cho tới khi ghép được.

Ví dụ đoạn con liên tiếp có tổng lớn nhất. Mỗi nút lưu bốn số: tổng cả đoạn, tổng lớn nhất của một phần đầu, tổng lớn nhất của một phần cuối, và đáp số. Khi ghép, đáp số là lớn nhất trong ba thứ: đáp số bên trái, đáp số bên phải, phần cuối bên trái cộng phần đầu bên phải.

## Chọn cấu trúc nào

| Việc cần làm | Dùng |
|---|---|
| Không sửa, hỏi tổng | [Mảng cộng dồn](/wiki/mang-cong-don/) |
| Không sửa, hỏi nhỏ nhất, lớn nhất, ƯCLN | [Sparse table](/wiki/sparse-table/) |
| Sửa một phần tử, hỏi tổng | [Fenwick](/wiki/cay-fenwick/) |
| Mọi trường hợp còn lại | Segment tree |
