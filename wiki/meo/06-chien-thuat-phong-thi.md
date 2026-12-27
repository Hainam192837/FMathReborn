---
title: Chiến thuật trong phòng thi
topic: Đi thi
summary: Đọc hết đề trước, lấy chắc điểm các subtask, và để dành thời gian kiểm tra.
keywords: subtask, thi hoc sinh gioi, hsg, phan bo thoi gian, an diem, chien thuat
---
## 15 phút đầu: đọc hết đề

Bài khó nhất không phải lúc nào cũng nằm cuối. Với mỗi bài, ghi ra giấy ba thứ: đề hỏi gì, giới hạn lớn nhất, và ý tưởng đầu tiên. Sau đó làm từ bài dễ nhất **với bạn**.

## Lấy điểm subtask

Đề thường chia điểm theo giới hạn. Ví dụ:

| Subtask | Giới hạn | Cách làm |
|---|---|---|
| 30% | $n \le 20$ | Thử mọi tập con |
| 30% | $n \le 2000$ | Hai vòng lặp |
| 40% | $n \le 2 \cdot 10^5$ | Lời giải đầy đủ |

Hai mức đầu viết trong 10 phút và gần như không thể sai. Làm chúng trước có ba cái lợi: có điểm ngay, hiểu đề kỹ hơn, và có sẵn bản trâu để [đối chiếu](/wiki/sinh-test-doi-chieu/) với lời giải đầy đủ.

Có thể ghép nhiều cách trong một bài nộp:

```cpp
if (n <= 20) {
    thu_moi_tap_con();        // chậm nhưng chắc chắn đúng
} else if (n <= 2000) {
    hai_vong_lap();
} else {
    loi_giai_day_du();        // nhanh, nhưng có thể còn sai
}
```

Khi chưa chắc lời giải đầy đủ, các test nhỏ vẫn an toàn vì chạy bằng bản trâu.

Đọc kỹ cả những subtask có điều kiện đặc biệt: "mọi $a_i$ bằng nhau", "đồ thị là một đường thẳng". Chúng cho điểm, và thường gợi ý luôn cho lời giải đầy đủ.

## Trước khi viết code

- Giải tay ví dụ của đề. Ra kết quả khác là hiểu sai đề.
- Tính độ phức tạp với giới hạn lớn nhất.
- Viết các bước ra giấy. Mắc kẹt trên giấy rẻ hơn mắc kẹt giữa 80 dòng code.

## Khi bị kẹt

- Quá 30 phút không tiến thêm: nộp phần đang có, chuyển sang bài khác.
- Thử với $n = 1, 2, 3, 4$ bằng tay, hoặc cho bản trâu in ra vài kết quả rồi tìm quy luật.
- Đi ngược từ đáp số. Hoặc hỏi: nếu biết trước đáp số thì kiểm tra nó có dễ không? Nếu dễ, thử [nhị phân đáp số](/wiki/tim-kiem-nhi-phan/).
- Sắp xếp dữ liệu có làm bài dễ hơn không?

## 15 phút cuối: không viết thêm thuật toán mới

Kiểm tra từng bài:

1. Đúng tên file bài làm, đúng tên file vào ra.
2. Đã xoá các dòng in để tìm lỗi.
3. Mảng đủ lớn cho giới hạn lớn nhất.
4. Chạy lại ví dụ sau lần sửa cuối cùng. Rất nhiều bài hỏng vì một lần "sửa nhẹ" không chạy lại.
5. Chạy thử $n = 1$ và $n$ lớn nhất.

## Sau khi thi

Giải lại những bài chưa làm được trong vòng vài ngày, khi còn nhớ mình đã kẹt ở đâu. Viết lại từ đầu, không chép. Đây là lúc tiến bộ nhanh nhất.
