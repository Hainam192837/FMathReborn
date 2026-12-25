---
title: Quy hoạch động: bắt đầu từ đâu
topic: Quy hoạch động
summary: Bốn câu hỏi để biến một bài đệ quy chậm thành một bảng tính nhanh.
keywords: dynamic programming, dp, qhd, de quy co nho, memo, truy hoi
problems: fmcauthang chiecbalo5 xauconchun dpkhovstao
---
Quy hoạch động là đệ quy có ghi nhớ: mỗi bài toán con chỉ giải một lần. Khó khăn không nằm ở code mà ở chỗ gọi tên đúng bài toán con.

## Bốn câu hỏi

1. **Trạng thái**: $d_i$ nghĩa là gì? Viết ra giấy một câu tiếng Việt đầy đủ. Viết không nổi thì chưa nên code.
2. **Chuyển**: bước cuối cùng để đến $i$ là gì? Mỗi khả năng của bước cuối cho một số hạng.
3. **Cơ sở**: trạng thái nhỏ nhất có giá trị bao nhiêu?
4. **Đáp số**: nằm ở $d_n$, hay là lớn nhất của cả bảng?

## Ví dụ: leo cầu thang

Có $n$ bậc, mỗi bước leo $1$, $2$ hoặc $3$ bậc. Có bao nhiêu cách?

1. $d_i$ là số cách đứng ở bậc $i$.
2. Bước cuối dài $1$, $2$ hoặc $3$, nên $d_i = d_{i-1} + d_{i-2} + d_{i-3}$.
3. $d_0 = 1$: có đúng một cách để đứng yên dưới đất.
4. Đáp số là $d_n$.

```cpp
vector<long long> d(n + 1);
d[0] = 1;
for (int i = 1; i <= n; i++)
    for (int step = 1; step <= 3 && step <= i; step++)
        d[i] = (d[i] + d[i - step]) % MOD;
```

Có bậc bị hỏng thì để $d_i = 0$ ở bậc đó. Bài toán đổi một chút, bảng cũng chỉ đổi một chút.

## Ví dụ: đi trên bảng

Từ ô trên trái đến ô dưới phải, chỉ sang phải hoặc xuống dưới, tổng các ô đi qua lớn nhất. Đến ô $(i, j)$ chỉ từ trên xuống hoặc từ trái sang:

$$d_{i,j} = a_{i,j} + \max(d_{i-1,j},\ d_{i,j-1})$$

Đánh số từ $1$. Nếu bảng có số âm, hàng $0$ và cột $0$ phải là $-\infty$ (trừ một ô cạnh ô xuất phát bằng $0$), nếu không chương trình sẽ "đi vào từ ngoài bảng".

## Viết xuôi hay đệ quy có nhớ

```cpp
long long memo[N];   // ban đầu toàn -1

long long go(int i) {
    if (i < 0) return 0;
    if (i == 0) return 1;
    long long &r = memo[i];
    if (r != -1) return r;
    return r = (go(i - 1) + go(i - 2) + go(i - 3)) % MOD;
}
```

- **Đệ quy có nhớ** dễ viết khi thứ tự tính không rõ ràng, và chỉ tính những trạng thái thật sự cần.
- **Vòng lặp** nhanh hơn, không lo tràn ngăn xếp, và dễ tiết kiệm bộ nhớ.

## In ra cách làm

Lưu thêm ở mỗi trạng thái: nó được tạo từ trạng thái nào. Sau đó đi ngược từ đáp số về cơ sở và đảo lại.

## Khi bí

- Thêm một chiều cho trạng thái: "đến $i$ **và** đã dùng $k$ lượt", "đến $i$ **và** phần tử cuối có được chọn không".
- Thử định nghĩa $d_i$ là kết quả tốt nhất **kết thúc đúng tại** $i$, thay vì trong $i$ phần tử đầu.
- Nhìn giới hạn: tích các chiều của bảng nhân với số cách chuyển phải vừa thời gian, xem [độ phức tạp](/wiki/do-phuc-tap/).
