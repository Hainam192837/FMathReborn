---
title: Hash xâu
topic: Xâu ký tự
summary: Biến xâu thành số để so sánh hai đoạn bất kỳ trong O(1).
keywords: hash, bam, rolling hash, so sanh xau con, palindrome, doi xung
problems: xaudaquy
---
So sánh hai đoạn dài của một xâu phải xem từng ký tự. Hash đổi mỗi đoạn thành **một con số**: hai đoạn giống nhau thì ra cùng một số, nên chỉ cần so hai số.

## Ý tưởng: coi xâu như một số

Nhìn xâu toàn chữ số trước cho dễ. Với xâu `31415`, đọc dần từ trái sang ta được các số 3, 31, 314, 3141, 31415. Muốn lấy đoạn `141` ở giữa thì lấy 3141 bỏ đi phần đầu là 3:

$$3141 - 3 \cdot 10^3 = 141$$

Với xâu bất kỳ, mỗi ký tự là một "chữ số" (mã của nó), và thay vì hệ cơ số $10$ ta dùng một cơ số lớn hơn $255$. Số nhận được dài quá nên chỉ giữ số dư khi chia cho một số nguyên tố rất lớn. Hai đoạn khác nhau mà trùng số dư thì gần như không bao giờ xảy ra.

## Hỏi hai đoạn có giống nhau không

Mỗi câu hỏi cho vị trí đầu và cuối của hai đoạn, đánh số từ $1$.

```text
Nhập:
abcabcd 3
1 3 4 6
1 2 2 3
1 4 4 7

In ra:
YES
NO
NO
```

```cpp
#include <bits/stdc++.h>
using namespace std;

const long long MOD = 2305843009213693951;     // số nguyên tố 2^61 - 1
const long long CO_SO = 911382323;             // hệ cơ số, chọn số lớn tuỳ ý

long long ma[1000005];        // ma[i] = số ứng với i ký tự đầu tiên
long long mu[1000005];        // mu[i] = CO_SO mũ i

// Nhân rồi lấy dư. Tích quá lớn với long long nên phải mượn __int128
long long nhan(long long a, long long b) {
    return (__int128)a * b % MOD;
}

// Số ứng với đoạn từ trai đến phai
long long ma_doan(int trai, int phai) {
    int do_dai = phai - trai + 1;
    long long phan_dau = nhan(ma[trai - 1], mu[do_dai]);
    return (ma[phai] - phan_dau + MOD) % MOD;
}

int main() {
    string s;
    int q;
    cin >> s >> q;
    int n = s.size();

    // Đọc dần từng ký tự: nhân với cơ số rồi cộng ký tự mới
    ma[0] = 0;
    mu[0] = 1;
    for (int i = 1; i <= n; i++) {
        ma[i] = (nhan(ma[i - 1], CO_SO) + s[i - 1]) % MOD;
        mu[i] = nhan(mu[i - 1], CO_SO);
    }

    for (int lan = 1; lan <= q; lan++) {
        int trai1, phai1, trai2, phai2;
        cin >> trai1 >> phai1 >> trai2 >> phai2;
        if (phai1 - trai1 != phai2 - trai2) {
            cout << "NO\n";                    // dài khác nhau thì khỏi so
        } else if (ma_doan(trai1, phai1) == ma_doan(trai2, phai2)) {
            cout << "YES\n";
        } else {
            cout << "NO\n";
        }
    }
    return 0;
}
```

So hash của hai xâu khác nhau thì phải dùng **cùng một** cơ số.

## Vì sao chọn số nguyên tố lớn như vậy

Với số nguyên tố cỡ $10^9$ và $10^5$ xâu cần so từng đôi, có khoảng $5 \cdot 10^9$ cặp, nên trùng nhầm gần như chắc chắn xảy ra. Với $2^{61} - 1$, tức khoảng $2 \cdot 10^{18}$, thì yên tâm.

Đừng để `unsigned long long` tự tràn thay cho phép lấy dư (tức là dùng $2^{64}$). Có loại xâu làm hỏng cách đó với **mọi** cơ số, và nhiều bộ test có sẵn xâu ấy.

Trong kỳ thi mà người khác đọc được code để phá bài (như Codeforces), cơ số viết cố định là một điểm yếu. Khi đó bỏ chữ `const` trước `CO_SO`, và chọn cơ số ngẫu nhiên ở đầu `main`:

```cpp
mt19937_64 ngau_nhien(chrono::steady_clock::now().time_since_epoch().count());
CO_SO = 1000 + ngau_nhien() % 1000000000000000000;
```

## Dùng vào việc gì

- **Tìm một xâu trong xâu khác**: so hash của nó với hash của mọi đoạn cùng độ dài.
- **Đếm số xâu con khác nhau có độ dài k**: cho hash của mọi đoạn dài k vào `set`.
- **Kiểm tra đoạn đối xứng**: tính thêm hash của xâu viết ngược. Đoạn từ `trai` đến `phai` của xâu gốc ứng với đoạn từ `n + 1 - phai` đến `n + 1 - trai` của xâu ngược.
- **Phần đầu chung dài nhất của hai vị trí**: [nhị phân](/wiki/tim-kiem-nhi-phan/) độ dài, mỗi lần so một hash, tổng $O(\log n)$.
- **So hai đoạn theo thứ tự từ điển**: tìm phần đầu chung dài nhất, rồi so ký tự kế tiếp.

Chỉ cần tìm một mẫu trong một xâu thì [KMP](/wiki/kmp/) cho kết quả chắc chắn đúng và cũng ngắn như vậy.
