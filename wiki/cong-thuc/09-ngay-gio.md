---
title: Ngày, giờ và đồng hồ
topic: Bảng và thời gian
summary: Đổi giờ phút giây, khoảng thời gian qua nửa đêm, năm nhuận, số ngày giữa hai ngày, thứ mấy, góc hai kim đồng hồ.
keywords: thoi gian, gio phut giay, nam nhuan, thu trong tuan, lich, kim dong ho, can chi, ngay thang nam, date, time, leap year, weekday
problems: hsg9hn22a fmdoigiay hsg12bp19a fmkimdongho fmtolich hsg9ag21a
---
Bài về thời gian chỉ có một mẹo: **đổi hết ra một đơn vị nhỏ nhất** (giây, phút, hoặc số ngày), tính như số bình thường, rồi đổi ngược lại.

## Giờ, phút, giây

| Cần | Viết |
|---|---|
| Đổi ra giây | `t = h * 3600 + m * 60 + s` |
| Lấy lại giờ, phút, giây | `t / 3600`, `t % 3600 / 60`, `t % 60` |
| Thời điểm sau `x` giây trên đồng hồ 24 giờ | `(t + x) % 86400` |
| Thời điểm trước `x` giây | `((t - x) % 86400 + 86400) % 86400` |
| Từ lúc `t1` đến lúc `t2`, có thể qua nửa đêm | `(t2 - t1 + 86400) % 86400` |

Ví dụ: ca trực bắt đầu và kết thúc lúc nào cho trước, tính thời gian trực. In đủ hai chữ số cho mỗi phần.

```text
Nhập:
22:15:30 06:05:10

In ra:
07:49:40
```

```cpp
#include <bits/stdc++.h>
using namespace std;

// Đọc một thời điểm dạng gio:phut:giay, trả về số giây tính từ 0 giờ
int doc_thoi_diem() {
    int gio, phut, giay;
    char hai_cham;
    cin >> gio >> hai_cham >> phut >> hai_cham >> giay;
    return gio * 3600 + phut * 60 + giay;
}

int main() {
    int bat_dau = doc_thoi_diem();
    int ket_thuc = doc_thoi_diem();
    int t = (ket_thuc - bat_dau + 86400) % 86400;
    printf("%02d:%02d:%02d", t / 3600, t % 3600 / 60, t % 60);
    return 0;
}
```

`%02d` nghĩa là in số nguyên chiếm ít nhất hai chỗ, thiếu thì thêm số $0$ ở trước.

## Năm nhuận và số ngày của tháng

Năm nhuận chia hết cho $400$, hoặc chia hết cho $4$ mà không chia hết cho $100$. Vậy $2000$ và $2024$ là năm nhuận, còn $1900$ và $2100$ thì không.

- Các tháng $4, 6, 9, 11$ có $30$ ngày.
- Tháng $2$ có $28$ ngày, năm nhuận có $29$.
- Các tháng còn lại có $31$ ngày.

## Số ngày giữa hai ngày, và thứ mấy

Đánh số mọi ngày: ngày 1/1 của năm 1 là ngày số $1$, hôm sau là ngày số $2$, cứ thế tiếp tục. Muốn biết hai ngày cách nhau bao lâu thì lấy hai số trừ nhau.

Trước năm $y$ có $y - 1$ năm trọn vẹn. Mỗi năm có $365$ ngày, cộng thêm mỗi năm nhuận một ngày. Số năm nhuận là

$$\left\lfloor \frac{y-1}{4} \right\rfloor - \left\lfloor \frac{y-1}{100} \right\rfloor + \left\lfloor \frac{y-1}{400} \right\rfloor$$

Ngày số $1$ rơi vào thứ Hai, nên lấy số của ngày chia cho $7$: dư $1$ là thứ Hai, dư $2$ là thứ Ba, …, dư $6$ là thứ Bảy, dư $0$ là Chủ nhật.

Nhập hai ngày dạng ngày, tháng, năm. In số ngày từ ngày đầu đến ngày sau, rồi thứ của ngày sau:

```text
Nhập:
30 4 1975
2 9 2026

In ra:
18753
Thu Tu
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int so_ngay_cua_thang[13] = {0, 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};

bool nam_nhuan(int nam) {
    return nam % 400 == 0 || (nam % 4 == 0 && nam % 100 != 0);
}

// Ngày này là ngày số mấy, tính từ 1/1 của năm 1
long long so_cua_ngay(int ngay, int thang, int nam) {
    long long truoc = nam - 1;                   // số năm trọn vẹn đã qua
    long long so = truoc * 365 + truoc / 4 - truoc / 100 + truoc / 400;
    for (int i = 1; i < thang; i++) {
        so += so_ngay_cua_thang[i];
    }
    if (thang > 2 && nam_nhuan(nam)) {
        so++;                                    // đã qua ngày 29 tháng 2
    }
    return so + ngay;
}

int main() {
    int ngay, thang, nam;
    cin >> ngay >> thang >> nam;
    long long dau = so_cua_ngay(ngay, thang, nam);
    cin >> ngay >> thang >> nam;
    long long cuoi = so_cua_ngay(ngay, thang, nam);
    cout << cuoi - dau << "\n";

    string ten_thu[7] = {"Chu nhat", "Thu Hai", "Thu Ba", "Thu Tu",
                         "Thu Nam", "Thu Sau", "Thu Bay"};
    cout << ten_thu[cuoi % 7];
    return 0;
}
```

Vài điều suy ra ngay:

- Sau $x$ ngày thì thứ tiến lên `x % 7` bước. Sau một năm thường, cùng ngày đó tiến một thứ; nếu ở giữa có ngày 29 tháng 2 thì tiến hai thứ.
- Lịch lặp lại y hệt sau $400$ năm, vì $400$ năm có $146097$ ngày, chia hết cho $7$.
- Đề tính cả ngày đầu lẫn ngày cuối thì cộng thêm $1$.

## Kim đồng hồ

Lúc $h$ giờ $m$ phút, kim phút chỉ góc $6m$ độ, kim giờ chỉ góc $30h + \dfrac{m}{2}$ độ (tính từ số 12). Góc giữa hai kim là

$$\frac{\lvert 60h - 11m \rvert}{2} \text{ độ}$$

với $h$ từ $0$ đến $11$. Nếu kết quả lớn hơn $180$ thì lấy $360$ trừ cho nó. Ví dụ lúc 3 giờ 30 phút: $\lvert 180 - 330 \rvert / 2 = 75$ độ.

Mỗi ngày (24 giờ) hai kim trùng nhau $22$ lần, và vuông góc $44$ lần. Từ lần trùng này tới lần trùng sau cách nhau $\dfrac{12}{11}$ giờ, khoảng 65 phút 27 giây.

## Tên năm âm lịch

Tên năm âm lịch gồm **can** lặp lại sau $10$ năm và **chi** (con giáp) lặp lại sau $12$ năm. Lấy năm trừ $4$ rồi chia lấy dư:

| Số dư | Can: `(nam - 4) % 10` | Chi: `(nam - 4) % 12` |
|---|---|---|
| 0 | Giáp | Tý |
| 1 | Ất | Sửu |
| 2 | Bính | Dần |
| 3 | Đinh | Mão |
| 4 | Mậu | Thìn |
| 5 | Kỷ | Tỵ |
| 6 | Canh | Ngọ |
| 7 | Tân | Mùi |
| 8 | Nhâm | Thân |
| 9 | Quý | Dậu |
| 10 | | Tuất |
| 11 | | Hợi |

Năm $2026$ trừ $4$ được $2022$, chia $10$ dư $2$ và chia $12$ dư $6$, vậy là năm Bính Ngọ. Người sinh trước Tết thì vẫn thuộc năm âm lịch cũ.

## Chuyển động và làm chung

| Bài toán | Đáp số |
|---|---|
| Hai xe cách nhau $s$, đi ngược chiều lại gần nhau với vận tốc $u$ và $v$ | gặp nhau sau $\dfrac{s}{u + v}$ |
| Xe sau nhanh hơn ($u > v$), đang cách xe trước $s$ | đuổi kịp sau $\dfrac{s}{u - v}$ |
| Đi nửa quãng đường với vận tốc $u$, nửa còn lại với vận tốc $v$ | vận tốc trung bình $\dfrac{2uv}{u + v}$ |
| Làm một mình thì người này mất $a$ giờ, người kia mất $b$ giờ | làm chung mất $\dfrac{ab}{a + b}$ giờ |
| Hai xe buýt cùng xuất bến, cứ $a$ phút và $b$ phút lại có một chuyến | cùng xuất bến lần nữa sau BCNN của $a$ và $b$ phút |
