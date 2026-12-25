---
title: Hash xâu
topic: Xâu ký tự
summary: Biến xâu thành số để so sánh hai đoạn bất kỳ trong O(1).
keywords: hash, bam, rolling hash, so sanh xau con, palindrome, doi xung
problems: xaudaquy
---
Coi xâu như một số viết trong hệ cơ số $B$, lấy dư cho một số nguyên tố lớn $M$. Hai xâu bằng nhau thì hash bằng nhau. Hash bằng nhau thì **gần như chắc chắn** hai xâu bằng nhau.

```cpp
typedef unsigned long long ull;

struct Hash {
    static const ull M = (1ULL << 61) - 1;
    vector<ull> h, p;

    static ull mul(ull a, ull b) { return (unsigned __int128)a * b % M; }

    Hash(const string &s, ull base) : h(s.size() + 1), p(s.size() + 1, 1) {
        for (size_t i = 0; i < s.size(); i++) {
            h[i + 1] = (mul(h[i], base) + (unsigned char)s[i]) % M;
            p[i + 1] = mul(p[i], base);
        }
    }

    ull get(int l, int r) const {  // hash của s[l..r], đánh số từ 0
        return (h[r + 1] + M - mul(h[l], p[r - l + 1])) % M;
    }
};
```

Hai đoạn bằng nhau khi độ dài bằng nhau và `get` bằng nhau. So hash của hai xâu khác nhau thì phải dùng **cùng một** `base`.

## Vì sao chọn $M = 2^{61} - 1$

Với $M \approx 10^9$ và $10^5$ xâu cần so từng đôi, có khoảng $5 \cdot 10^9$ cặp, nên trùng nhầm gần như chắc chắn xảy ra. Đây là nghịch lý ngày sinh. Với $M \approx 2 \cdot 10^{18}$ thì yên tâm.

Trong kỳ thi có thể bị người khác phá bài (như Codeforces), hãy chọn `base` ngẫu nhiên lúc chạy:

```cpp
mt19937_64 rng(chrono::steady_clock::now().time_since_epoch().count());
ull base = rng() % (Hash::M - 1000) + 500;
```

Đừng dùng cách để `unsigned long long` tự tràn (tức $M = 2^{64}$). Có loại xâu làm hỏng nó với **mọi** cơ số, và nhiều bộ test có sẵn xâu đó.

## Dùng vào việc gì

- **Tìm xâu $t$ trong $s$**: so hash của $t$ với hash của mọi đoạn cùng độ dài.
- **Đếm số xâu con khác nhau có độ dài $k$**: cho hash của mọi đoạn vào `set`.
- **Kiểm tra đoạn đối xứng**: dựng thêm hash của xâu viết ngược. Đoạn $[l, r]$ của $s$ ứng với đoạn $[n-1-r,\ n-1-l]$ của xâu ngược.
- **Phần đầu chung dài nhất của hai vị trí**: [nhị phân](/wiki/tim-kiem-nhi-phan/) độ dài, mỗi lần so một hash, tổng $O(\log n)$.
- **So hai đoạn theo thứ tự từ điển**: tìm phần đầu chung dài nhất, rồi so ký tự kế tiếp.

Chỉ cần tìm một mẫu trong một xâu thì [KMP](/wiki/kmp/) cho kết quả chắc chắn đúng và cũng ngắn như vậy.
