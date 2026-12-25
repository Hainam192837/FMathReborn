---
title: Độ phức tạp: nhìn giới hạn, đoán thuật toán
topic: Nền tảng
summary: Ước lượng số phép tính trước khi viết code, để biết cách làm có kịp giờ không.
keywords: big o, do phuc tap, tle, gioi han
problems: fmtongdoan demsotslda
---
Trước khi viết code, hãy trả lời một câu: với dữ liệu lớn nhất trong đề, chương trình phải làm khoảng bao nhiêu phép tính? Máy chấm làm được chừng $10^8$ phép tính đơn giản mỗi giây với C++, còn Python chậm hơn vài chục lần.

## Bảng tra nhanh

Giả sử giới hạn thời gian là 1 giây và viết bằng C++.

| Giới hạn của $n$ | Độ phức tạp chịu được | Thường là |
|---|---|---|
| $n \le 10$ | $O(n!)$ | Thử mọi hoán vị |
| $n \le 20$ | $O(2^n \cdot n)$ | Thử mọi tập con, bitmask |
| $n \le 400$ | $O(n^3)$ | Floyd, quy hoạch động ba vòng lặp |
| $n \le 5000$ | $O(n^2)$ | Hai vòng lặp, quy hoạch động hai chiều |
| $n \le 10^6$ | $O(n \log n)$ | Sắp xếp, nhị phân, `set`, `map` |
| $n \le 10^7$ | $O(n)$ | Một vòng lặp, sàng nguyên tố |
| $n \le 10^{14}$ | $O(\sqrt n)$ | Duyệt ước, phân tích thừa số |
| $n \le 10^{18}$ | $O(\log n)$ hoặc $O(1)$ | Luỹ thừa nhanh, công thức |

Bảng này dùng theo chiều ngược lại cũng rất lợi: đề cho $n \le 2 \cdot 10^5$ nghĩa là người ra đề đang chờ một lời giải $O(n \log n)$, đừng mất thời gian với hai vòng lặp lồng nhau.

## Cách đếm

- Các đoạn code nối tiếp nhau thì cộng, và chỉ giữ số hạng lớn nhất: $O(n) + O(n^2) = O(n^2)$.
- Các vòng lặp lồng nhau thì nhân.
- Bỏ hằng số: $3n$ và $n$ đều là $O(n)$.
- Mỗi bước chia đôi phần còn lại thì có $O(\log n)$ bước. $\log_2 10^6 \approx 20$ và $\log_2 10^{18} \approx 60$, nên $\log$ gần như miễn phí.

## Chỗ dễ đếm nhầm

Vòng lặp này không phải $O(n^2)$:

```cpp
for (int i = 1; i <= n; i++)
    for (int j = i; j <= n; j += i)
        cnt[j]++;
```

Số bước là $n + n/2 + n/3 + \dots + 1$, tức $O(n \log n)$. Đây là cách đếm số ước của mọi số từ $1$ đến $n$, chạy tốt với $n = 10^6$.

Ngược lại, có những phép trông như một bước nhưng không phải:

- `s = s + c` với xâu dài sẽ chép lại cả xâu, lặp $n$ lần là $O(n^2)$. Hãy dùng `s += c`.
- `v.erase(v.begin())` dồn cả dãy lên một ô, mất $O(n)$.
- Truyền `vector` vào hàm mà quên dấu `&` thì mỗi lần gọi chép lại toàn bộ.

## Bộ nhớ

Một `int` chiếm 4 byte, một `long long` chiếm 8 byte. Mảng $10^6$ số `int` tốn 4 MB, mảng hai chiều $5000 \times 5000$ số `int` tốn 100 MB. Đề cho 256 MB thì mảng $10^4 \times 10^4$ số `int` (400 MB) chắc chắn không vừa.
