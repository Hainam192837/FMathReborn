---
title: Bị WA, TLE, RTE, MLE thì làm gì
topic: Khi viết code
summary: Mỗi kết quả chấm chỉ ra một loại lỗi. Tìm theo danh sách này trước khi sửa mò.
keywords: wa, tle, rte, mle, ir, ce, ole, loi, debug, sai dap an, qua thoi gian
---
Trang [ý nghĩa kết quả chấm](/about/codes/) giải thích từng ký hiệu. Bài này nói phải tìm lỗi ở đâu.

## WA: sai đáp án

Kiểm tra lần lượt:

1. Chạy lại ví dụ trong đề, so từng ký tự.
2. Tràn số. Tích hai số `int`, tổng cả dãy, số cặp đều cần `long long`. Xem [tràn số](/wiki/tran-so/).
3. Trường hợp nhỏ nhất: $n = 1$, mọi số bằng nhau, toàn số âm, toàn số $0$.
4. Biến chưa đặt giá trị ban đầu, hoặc quên xoá mảng giữa các bộ test.
5. Giá trị đầu của `max` là $0$ trong khi mọi số đều âm.
6. Đọc sót đề: chỉ số từ $0$ hay từ $1$, đoạn con hay dãy con, in `YES` hay `Yes`.

Vẫn không ra thì đừng nhìn code nữa, hãy [sinh test để đối chiếu](/wiki/sinh-test-doi-chieu/).

## TLE: quá thời gian

- Tính lại [độ phức tạp](/wiki/do-phuc-tap/) với giới hạn lớn nhất. Vượt $10^9$ thì phải đổi thuật toán, tối ưu lặt vặt không cứu được.
- Độ phức tạp đã đúng mà vẫn chậm: kiểm tra [đọc ghi nhanh](/wiki/doc-ghi-du-lieu/) và `endl`. Hàm gọi nhiều lần mà nhận cả `vector` hoặc `string` thì mỗi lần gọi là một lần chép, thêm `&` vào sau kiểu để khỏi chép. Trên `set` thì viết `s.lower_bound(x)`, đừng viết `lower_bound(s.begin(), s.end(), x)`.
- Vòng lặp vô hạn: tìm kiếm nhị phân mà `trai` và `phai` đứng yên, hoặc `while` mà biến trong điều kiện không bao giờ đổi.
- Python đúng thuật toán mà vẫn chậm: nộp bằng PyPy, hoặc viết lại bằng C++.

## RTE: chương trình dừng giữa chừng

- Truy cập ngoài mảng. Mảng cho $n$ phần tử đánh số từ $1$ phải có $n + 1$ ô.
- Chia cho $0$, hoặc lấy dư cho $0$.
- Gọi `front()`, `top()`, `back()` khi đang rỗng.
- Đệ quy quá sâu, hoặc đệ quy không có điểm dừng.
- Hàm so sánh của `sort` viết `<=` thay vì `<`.
- Mảng lớn khai báo trong `main`. Hãy đưa ra ngoài hoặc dùng `vector`.

Tìm lỗi truy cập ngoài mảng trên máy mình bằng cách biên dịch thêm cờ kiểm tra. Khi chạy, nó báo đúng dòng bị lỗi:

```text
g++ -std=c++14 -g -fsanitize=address,undefined -D_GLIBCXX_DEBUG bai1.cpp -o bai1
```

MinGW trên Windows không có `-fsanitize`. Khi đó bỏ cờ này đi, `-D_GLIBCXX_DEBUG` vẫn bắt được lỗi chỉ số của `vector`.

## MLE: quá bộ nhớ

Cộng dung lượng các mảng: `int` 4 byte, `long long` 8 byte. Bảng quy hoạch động hai chiều thường chỉ cần giữ hai hàng. Hàng đợi BFS phình to thường do đánh dấu quá muộn.

## IR và CE

**IR** là chương trình trả về mã khác $0$. Với C++, hãy xem có chỗ nào `return 1` trong `main` hoặc gọi `exit(1)` không. Với Python, đây là một lỗi chưa bắt (chia cho $0$, chỉ số sai, thiếu thư viện).

**CE** là không dịch được. Bấm vào bài nộp để đọc thông báo, và sửa lỗi **đầu tiên** trước, các lỗi sau thường chỉ là hệ quả. Dịch được ở máy mình mà không dịch được ở đây thì thường do thiếu `#include`, hoặc chọn nhầm phiên bản C++.

## Sai đúng một test cuối

Gần như luôn là một trong ba thứ: tràn số, $n$ lớn nhất, hoặc $n = 1$. Tự tạo một test có $n$ lớn nhất với mọi giá trị lớn nhất rồi chạy thử trước khi nộp.
