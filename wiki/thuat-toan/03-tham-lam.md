---
title: Tham lam và sắp xếp
topic: Nền tảng
summary: Mỗi bước chọn cái tốt nhất trước mắt. Khó ở chỗ chứng minh, và ở chỗ chọn đúng tiêu chí sắp xếp.
keywords: greedy, tham lam, sort, sap xep, chon hoat dong, comparator
problems: fmlichhop fmathkhait hungry1234 thangmay12 shurimaazr
---
Thuật toán tham lam không nhìn lại: chọn xong là chọn luôn. Nó ngắn, chạy nhanh, và rất dễ sai nếu chỉ dựa vào cảm giác.

## Ví dụ: chọn nhiều cuộc họp nhất

Có $n$ cuộc họp, mỗi cuộc có giờ bắt đầu và giờ kết thúc. Một phòng chỉ họp được một cuộc mỗi lúc. Hỏi nhận được nhiều nhất bao nhiêu cuộc?

Ba tiêu chí nghe đều hợp lý: cuộc bắt đầu sớm nhất, cuộc ngắn nhất, cuộc **kết thúc** sớm nhất. Chỉ tiêu chí cuối đúng.

Lý do: lấy một lời giải tối ưu bất kỳ, đổi cuộc họp đầu tiên của nó thành cuộc kết thúc sớm nhất. Phòng trống sớm hơn hoặc bằng lúc trước nên các cuộc sau vẫn họp được, số cuộc không đổi. Vậy luôn có lời giải tối ưu bắt đầu bằng cuộc kết thúc sớm nhất. Cách lập luận này gọi là **đổi chỗ**, dùng được cho hầu hết bài tham lam.

```text
Nhập:
4
3 6
1 3
2 5
6 8

In ra:
3
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct CuocHop {
    int bat_dau;
    int ket_thuc;
};

// Trả lời câu hỏi: x có phải đứng trước y không?
bool ket_thuc_som_hon(CuocHop x, CuocHop y) {
    return x.ket_thuc < y.ket_thuc;
}

CuocHop hop[100005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> hop[i].bat_dau >> hop[i].ket_thuc;
    }

    // Bước 1: xếp các cuộc họp theo giờ kết thúc tăng dần
    sort(hop + 1, hop + n + 1, ket_thuc_som_hon);

    // Bước 2: đi từ đầu, cuộc nào họp được thì nhận luôn
    int so_cuoc = 1;                      // luôn nhận cuộc kết thúc sớm nhất
    int gio_ranh = hop[1].ket_thuc;       // phòng trống từ giờ này
    for (int i = 2; i <= n; i++) {
        if (hop[i].bat_dau >= gio_ranh) {
            so_cuoc++;
            gio_ranh = hop[i].ket_thuc;
        }
    }
    cout << so_cuoc;
    return 0;
}
```

Trong ví dụ, sau khi xếp ta có các cuộc 1–3, 2–5, 3–6, 6–8. Nhận 1–3, bỏ 2–5 vì phòng chưa trống, nhận 3–6, nhận 6–8.

## Viết hàm so sánh

Muốn `sort` xếp theo ý mình thì đưa cho nó một hàm trả lời câu "x có phải đứng **trước** y không". Ví dụ xếp các món hàng theo giá tăng dần, món nào cùng giá thì món nặng hơn đứng trước:

```text
Nhập:
4
20 5
10 3
20 8
10 1

In ra:
10 3
10 1
20 8
20 5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

struct MonHang {
    int gia;
    int nang;
};

// Trả về true khi x phải đứng trước y
bool dung_truoc(MonHang x, MonHang y) {
    if (x.gia != y.gia) {
        return x.gia < y.gia;       // khác giá: rẻ hơn đứng trước
    }
    return x.nang > y.nang;         // cùng giá: nặng hơn đứng trước
}

MonHang hang[100005];

int main() {
    int n;
    cin >> n;
    for (int i = 1; i <= n; i++) {
        cin >> hang[i].gia >> hang[i].nang;
    }

    sort(hang + 1, hang + n + 1, dung_truoc);

    for (int i = 1; i <= n; i++) {
        cout << hang[i].gia << " " << hang[i].nang << "\n";
    }
    return 0;
}
```

Hai phần tử bằng nhau thì hàm phải trả về `false`. Viết `<=` thay cho `<` có thể làm chương trình chết giữa chừng (RE), và lỗi này chỉ hiện ở test lớn.

## Trước khi tin một ý tham lam

1. Thử tay vài bộ nhỏ, nhất là bộ có hai phần tử bằng nhau.
2. Tìm phản ví dụ: tự hỏi "nếu lần này mình không lấy cái tốt nhất thì có lợi gì không?".
3. Vẫn chưa chắc thì viết thêm bản thử mọi cách và [sinh test để đối chiếu](/wiki/sinh-test-doi-chieu/). Vài phút này rẻ hơn nhiều so với nộp sai năm lần.

Bài đổi tiền là ví dụ kinh điển của tham lam hỏng: có các tờ $1, 3, 4$ và cần đổi $6$. Lấy tờ lớn nhất trước được $4 + 1 + 1$, ba tờ, trong khi $3 + 3$ chỉ cần hai. Bài này phải dùng [quy hoạch động](/wiki/bai-toan-cai-tui/).
