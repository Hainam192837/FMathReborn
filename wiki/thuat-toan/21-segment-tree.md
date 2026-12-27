---
title: Segment tree
topic: Cấu trúc dữ liệu
summary: Hỏi tổng, nhỏ nhất, lớn nhất trên đoạn bất kỳ và sửa cả đoạn, đều trong O(log n).
keywords: segment tree, cay phan doan, lazy propagation, cap nhat doan, rmq
---
Chia dãy làm đôi, mỗi nửa lại chia đôi, cho tới từng phần tử. Mỗi nút giữ sẵn kết quả của đoạn nó quản lý. Với dãy 4 phần tử:

```text
                nút 1: đoạn 1..4
        nút 2: đoạn 1..2        nút 3: đoạn 3..4
    nút 4: 1    nút 5: 2    nút 6: 3    nút 7: 4
```

Nút `x` có hai con là `2 * x` và `2 * x + 1`. Đoạn nào cũng ghép được từ vài nút, ví dụ đoạn 2..4 gồm nút 5 và nút 3.

## Sửa một phần tử, hỏi số nhỏ nhất trên đoạn

Lệnh `1 i x` là đổi phần tử thứ $i$ thành $x$. Lệnh `2 trai phai` là hỏi số nhỏ nhất từ vị trí `trai` đến vị trí `phai`.

```text
Nhập:
5 3
5 2 8 6 3
2 1 4
1 2 9
2 1 4

In ra:
2
5
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const int VO_CUNG = 2000000000;       // lớn hơn mọi số trong đề

int n, q;
int a[100005];
int cay[400005];                      // cay[nut] = số nhỏ nhất trong đoạn của nút

// Dựng nút quản lý đoạn từ dau đến cuoi
void dung(int nut, int dau, int cuoi) {
    if (dau == cuoi) {                // đoạn chỉ có một phần tử
        cay[nut] = a[dau];
        return;
    }
    int giua = (dau + cuoi) / 2;
    dung(2 * nut, dau, giua);             // con trái quản lý nửa đầu
    dung(2 * nut + 1, giua + 1, cuoi);    // con phải quản lý nửa sau
    cay[nut] = min(cay[2 * nut], cay[2 * nut + 1]);
}

// Đổi phần tử thứ i thành x
void sua(int nut, int dau, int cuoi, int i, int x) {
    if (dau == cuoi) {                // đã tới đúng phần tử i
        cay[nut] = x;
        return;
    }
    int giua = (dau + cuoi) / 2;
    if (i <= giua) {
        sua(2 * nut, dau, giua, i, x);
    } else {
        sua(2 * nut + 1, giua + 1, cuoi, i, x);
    }
    cay[nut] = min(cay[2 * nut], cay[2 * nut + 1]);    // con đổi thì tính lại cha
}

// Số nhỏ nhất trong đoạn từ trai đến phai
int hoi(int nut, int dau, int cuoi, int trai, int phai) {
    if (cuoi < trai || phai < dau) {  // đoạn của nút nằm hẳn bên ngoài
        return VO_CUNG;
    }
    if (trai <= dau && cuoi <= phai) {    // đoạn của nút nằm trọn bên trong
        return cay[nut];
    }
    int giua = (dau + cuoi) / 2;          // nằm một phần: hỏi cả hai con
    int ben_trai = hoi(2 * nut, dau, giua, trai, phai);
    int ben_phai = hoi(2 * nut + 1, giua + 1, cuoi, trai, phai);
    return min(ben_trai, ben_phai);
}

int main() {
    cin >> n >> q;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
    }
    dung(1, 1, n);                    // nút 1 quản lý cả dãy

    for (int lan = 1; lan <= q; lan++) {
        int lenh, u, v;
        cin >> lenh >> u >> v;
        if (lenh == 1) {
            sua(1, 1, n, u, v);
        } else {
            cout << hoi(1, 1, n, u, v) << "\n";
        }
    }
    return 0;
}
```

Cây cần khoảng $4n$ ô, nên với $n$ đến $10^5$ thì khai báo 400005.

Đổi `min` thành `max` hoặc phép cộng là có cây khác. Nhớ đổi luôn giá trị trả về khi đoạn nằm hẳn bên ngoài: tính tổng thì trả về $0$, tìm lớn nhất thì trả về một số rất nhỏ.

## Cộng cả đoạn, hỏi tổng cả đoạn

Cộng vào một đoạn dài mà sửa từng phần tử thì quá chậm. Thay vào đó, khi gặp nút nằm trọn trong đoạn cần cộng, ta sửa nút đó rồi **ghi nợ**: "mọi phần tử bên dưới còn được cộng thêm ngần này". Khi nào phải đi xuống dưới thì mới trả nợ cho hai con. Kỹ thuật này gọi là *lazy propagation*.

Lệnh `1 trai phai x` là cộng $x$ vào cả đoạn. Lệnh `2 trai phai` là hỏi tổng của đoạn. Ban đầu dãy toàn số $0$.

```text
Nhập:
5 4
1 1 3 10
1 2 5 1
2 1 5
2 3 4

In ra:
34
12
```

```cpp
#include <bits/stdc++.h>
using namespace std;

int n, q;
// tong[nut] = tổng đoạn của nút
long long tong[400005];

// no[nut] = mỗi phần tử bên dưới còn được cộng thêm bao nhiêu
long long no[400005];

// Cộng x vào mọi phần tử của nút này, và ghi nợ cho các nút bên dưới
void cong_ca_nut(int nut, int dau, int cuoi, long long x) {
    int so_phan_tu = cuoi - dau + 1;
    tong[nut] += x * so_phan_tu;
    no[nut] += x;
}

// Trả nợ cho hai con trước khi đi xuống
void tra_no(int nut, int dau, int cuoi) {
    int giua = (dau + cuoi) / 2;
    cong_ca_nut(2 * nut, dau, giua, no[nut]);
    cong_ca_nut(2 * nut + 1, giua + 1, cuoi, no[nut]);
    no[nut] = 0;
}

void cong_doan(int nut, int dau, int cuoi, int trai, int phai, long long x) {
    if (cuoi < trai || phai < dau) {          // nằm hẳn bên ngoài
        return;
    }
    if (trai <= dau && cuoi <= phai) {        // nằm trọn bên trong
        cong_ca_nut(nut, dau, cuoi, x);
        return;
    }
    tra_no(nut, dau, cuoi);
    int giua = (dau + cuoi) / 2;
    cong_doan(2 * nut, dau, giua, trai, phai, x);
    cong_doan(2 * nut + 1, giua + 1, cuoi, trai, phai, x);
    tong[nut] = tong[2 * nut] + tong[2 * nut + 1];
}

long long tong_doan(int nut, int dau, int cuoi, int trai, int phai) {
    if (cuoi < trai || phai < dau) {
        return 0;
    }
    if (trai <= dau && cuoi <= phai) {
        return tong[nut];
    }
    tra_no(nut, dau, cuoi);
    int giua = (dau + cuoi) / 2;
    long long ben_trai = tong_doan(2 * nut, dau, giua, trai, phai);
    long long ben_phai = tong_doan(2 * nut + 1, giua + 1, cuoi, trai, phai);
    return ben_trai + ben_phai;
}

int main() {
    cin >> n >> q;
    for (int lan = 1; lan <= q; lan++) {
        int lenh, trai, phai;
        cin >> lenh >> trai >> phai;
        if (lenh == 1) {
            long long x;
            cin >> x;
            cong_doan(1, 1, n, trai, phai, x);
        } else {
            cout << tong_doan(1, 1, n, trai, phai) << "\n";
        }
    }
    return 0;
}
```

## Tự thiết kế một nút

Hãy hỏi: biết kết quả của nửa trái và nửa phải, có ghép được kết quả cả đoạn không? Không ghép được thì lưu thêm thông tin cho tới khi ghép được.

Ví dụ tìm đoạn con liên tiếp có tổng lớn nhất. Đoạn tốt nhất có thể nằm vắt qua ranh giới giữa hai nửa, nên mỗi nút phải lưu bốn số:

```cpp
struct Nut {
    long long tong;         // tổng cả đoạn
    long long dau;          // tổng lớn nhất của một phần bắt đầu từ đầu đoạn
    long long cuoi;         // tổng lớn nhất của một phần kết thúc ở cuối đoạn
    long long tot_nhat;     // đáp số của đoạn này
};

Nut ghep(Nut trai, Nut phai) {
    Nut moi;
    moi.tong = trai.tong + phai.tong;
    moi.dau = max(trai.dau, trai.tong + phai.dau);
    moi.cuoi = max(phai.cuoi, phai.tong + trai.cuoi);
    long long vat_qua_giua = trai.cuoi + phai.dau;
    moi.tot_nhat = max(vat_qua_giua, max(trai.tot_nhat, phai.tot_nhat));
    return moi;
}
```

Đoạn chỉ có một phần tử thì cả bốn số đều bằng phần tử đó. Phần còn lại của cây giữ nguyên, chỉ thay `min` bằng `ghep`.

## Chọn cấu trúc nào

| Việc cần làm | Dùng |
|---|---|
| Không sửa, hỏi tổng | [Mảng cộng dồn](/wiki/mang-cong-don/) |
| Không sửa, hỏi nhỏ nhất, lớn nhất, ƯCLN | [Sparse table](/wiki/sparse-table/) |
| Sửa một phần tử, hỏi tổng | [Fenwick](/wiki/cay-fenwick/) |
| Mọi trường hợp còn lại | Segment tree |
