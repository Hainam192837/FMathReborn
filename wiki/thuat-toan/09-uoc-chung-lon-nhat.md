---
title: ƯCLN, BCNN và Euclid mở rộng
topic: Số học
summary: Thuật toán Euclid, cách tránh tràn khi tính bội chung, và giải phương trình ax + by = c.
keywords: gcd, lcm, ucln, bcnn, euclid mo rong, phuong trinh nghiem nguyen
---
## Euclid

$\gcd(a, b) = \gcd(b, a \bmod b)$, dừng khi $b = 0$. Mỗi hai bước thì số giảm ít nhất một nửa nên chỉ mất $O(\log n)$.

```cpp
long long gcd_of(long long a, long long b) {
    while (b) {
        a %= b;
        swap(a, b);
    }
    return a;
}
```

Có sẵn trong C++: `__gcd(a, b)` dùng được ở mọi bản, `gcd(a, b)` và `lcm(a, b)` có từ C++17. Với `__gcd`, hai tham số phải cùng kiểu: `__gcd(x, 10LL)` khi `x` là `long long`.

## Bội chung nhỏ nhất

$$\operatorname{lcm}(a, b) = \frac{a}{\gcd(a, b)} \cdot b$$

Chia trước rồi mới nhân. Viết `a * b / gcd` có thể tràn dù kết quả cuối vẫn vừa kiểu dữ liệu.

ƯCLN của cả dãy thì tính dồn: `g = 0`, rồi `g = gcd(g, x)` với từng phần tử. Bắt đầu từ $0$ được vì $\gcd(0, x) = x$. BCNN của cả dãy thì phải cẩn thận hơn: nó tăng rất nhanh, chỉ $40$ số đầu tiên đã có BCNN khoảng $5 \cdot 10^{15}$.

## Rút gọn phân số

Chia cả tử và mẫu cho ƯCLN của chúng. Có số âm thì nhớ lấy giá trị tuyệt đối trước khi tính ƯCLN, và đưa dấu lên tử.

## Euclid mở rộng

Tìm thêm $x, y$ sao cho $ax + by = \gcd(a, b)$.

```cpp
long long extended(long long a, long long b, long long &x, long long &y) {
    if (b == 0) {
        x = 1;
        y = 0;
        return a;
    }
    long long x1, y1;
    long long g = extended(b, a % b, x1, y1);
    x = y1;
    y = x1 - a / b * y1;
    return g;
}
```

Phương trình $ax + by = c$ có nghiệm nguyên khi và chỉ khi $c$ chia hết cho $g = \gcd(a, b)$. Khi đó nhân $x, y$ ở trên với $c / g$ để được một nghiệm. Mọi nghiệm khác có dạng

$$x + k \cdot \frac{b}{g}, \qquad y - k \cdot \frac{a}{g}$$

với $k$ nguyên bất kỳ.

## Khi nào nghĩ tới ƯCLN

- Cắt hình chữ nhật thành các hình vuông bằng nhau, lớn nhất có thể.
- Các bước nhảy độ dài $a$ và $b$ (tới lui tuỳ ý): đến được đúng những vị trí chia hết cho $\gcd(a, b)$.
- Số điểm nguyên trên đoạn thẳng nối $(0, 0)$ với $(a, b)$ là $\gcd(a, b) + 1$, khi $a, b$ không âm và không cùng bằng $0$.
