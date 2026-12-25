---
title: Tham lam và sắp xếp
topic: Nền tảng
summary: Mỗi bước chọn cái tốt nhất trước mắt. Khó ở chỗ chứng minh, và ở chỗ chọn đúng tiêu chí sắp xếp.
keywords: greedy, tham lam, sort, sap xep, chon hoat dong, comparator
problems: fmlichhop fmathkhait hungry1234 thangmay12 shurimaazr
---
Thuật toán tham lam không nhìn lại: chọn xong là chọn luôn. Nó ngắn, chạy nhanh, và rất dễ sai nếu chỉ dựa vào cảm giác.

## Ví dụ: chọn nhiều cuộc họp nhất

Có $n$ cuộc họp, cuộc thứ $i$ từ giờ $s_i$ đến giờ $f_i$. Một phòng chỉ họp được một cuộc mỗi lúc. Hỏi nhận được nhiều nhất bao nhiêu cuộc?

Ba tiêu chí nghe đều hợp lý: cuộc bắt đầu sớm nhất, cuộc ngắn nhất, cuộc **kết thúc** sớm nhất. Chỉ tiêu chí cuối đúng.

Lý do: lấy một lời giải tối ưu bất kỳ, đổi cuộc họp đầu tiên của nó thành cuộc kết thúc sớm nhất. Phòng trống sớm hơn hoặc bằng lúc trước nên các cuộc sau vẫn họp được, số cuộc không đổi. Vậy luôn có lời giải tối ưu bắt đầu bằng cuộc kết thúc sớm nhất. Cách lập luận này gọi là **đổi chỗ**, dùng được cho hầu hết bài tham lam.

```cpp
#include <bits/stdc++.h>
using namespace std;

int main() {
    int n;
    cin >> n;
    vector<pair<int, int>> a(n);
    for (auto &x : a) cin >> x.second >> x.first;  // first là giờ kết thúc
    sort(a.begin(), a.end());
    int free_from = INT_MIN, count = 0;
    for (auto &x : a) {
        if (x.second >= free_from) {
            free_from = x.first;
            count++;
        }
    }
    cout << count;
}
```

## Viết hàm so sánh

```cpp
sort(a.begin(), a.end(), [](const Item &x, const Item &y) {
    if (x.price != y.price) return x.price < y.price;  // giá tăng dần
    return x.weight > y.weight;                        // cùng giá thì nặng trước
});
```

Hàm so sánh trả lời câu "x có phải đứng **trước** y không". Hai phần tử bằng nhau thì phải trả về `false`. Viết `<=` thay cho `<` có thể làm chương trình chết giữa chừng (RE), và lỗi này chỉ hiện ở test lớn.

## Trước khi tin một ý tham lam

1. Thử tay vài bộ nhỏ, nhất là bộ có hai phần tử bằng nhau.
2. Tìm phản ví dụ: tự hỏi "nếu lần này mình không lấy cái tốt nhất thì có lợi gì không?".
3. Vẫn chưa chắc thì viết thêm bản thử mọi cách và [sinh test để đối chiếu](/wiki/sinh-test-doi-chieu/). Vài phút này rẻ hơn nhiều so với nộp sai năm lần.

Bài đổi tiền là ví dụ kinh điển của tham lam hỏng: có các tờ $1, 3, 4$ và cần đổi $6$. Lấy tờ lớn nhất trước được $4 + 1 + 1$, ba tờ, trong khi $3 + 3$ chỉ cần hai. Bài này phải dùng [quy hoạch động](/wiki/bai-toan-cai-tui/).
