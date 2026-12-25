---
title: Xâu và ký tự trong C++
topic: C++
summary: Cắt, tìm, thay, đổi số sang xâu, tách từ, và các phép với mã ASCII.
keywords: string, substr, find, stoi, to_string, stringstream, getline, toupper, isdigit, ascii
problems: xaudaquy heartbroke probl5lvlb
---
## Thao tác thường dùng

| Viết | Kết quả với `s = "hello"` |
|---|---|
| `s.size()` | `5` |
| `s.substr(1, 3)` | `"ell"`: từ vị trí 1, lấy **3 ký tự** |
| `s.substr(2)` | `"llo"`: từ vị trí 2 đến hết |
| `s.find("lo")` | `3` |
| `s.find("xyz")` | `string::npos` |
| `s.rfind('l')` | `3`: lần xuất hiện cuối |
| `s.insert(1, "--")` | `"h--ello"` |
| `s.erase(1, 2)` | `"hlo"`: từ vị trí 1, xoá 2 ký tự |
| `s.replace(0, 1, "J")` | `"Jello"` |

Tham số thứ hai của `substr` là **số ký tự**, không phải vị trí cuối. Đoạn từ $l$ đến $r$ là `s.substr(l, r - l + 1)`.

`find` trả về một số không âm rất lớn khi không thấy. Đừng so với `-1` qua biến `int`, hãy viết `s.find(t) != string::npos`.

```cpp
// đếm số lần t xuất hiện trong s, tính cả các lần đè lên nhau
int times = 0;
for (size_t p = s.find(t); p != string::npos; p = s.find(t, p + 1)) times++;
```

## Đổi qua lại giữa số và xâu

```cpp
int a = stoi("123");
long long b = stoll("123456789012");
double c = stod("3.14");
string d = to_string(456);
int from_binary = stoi("1011", nullptr, 2);   // 11
string binary = bitset<8>(11).to_string();    // "00001011"
```

`stoi` làm chương trình chết nếu xâu không bắt đầu bằng số, hoặc số quá lớn.

## Ký tự là số

Mỗi ký tự có một mã. Ba mốc đáng nhớ: `'0'` là $48$, `'A'` là $65$, `'a'` là $97$. Không cần thuộc mã, chỉ cần trừ:

```cpp
int digit = c - '0';                 // '7' thành 7
int order = c - 'a';                 // 'a' thành 0, 'z' thành 25
char next = (c - 'a' + 3) % 26 + 'a';  // dịch 3 chữ cái, quay vòng
```

| Hàm | Kiểm tra hoặc đổi |
|---|---|
| `isdigit(c)` | Chữ số |
| `isalpha(c)` | Chữ cái |
| `isalnum(c)` | Chữ cái hoặc chữ số |
| `isupper(c)`, `islower(c)` | Chữ hoa, chữ thường |
| `toupper(c)`, `tolower(c)` | Đổi hoa, thường |

`toupper` trả về `int`. Viết `cout << toupper(c)` sẽ in ra một con số, hãy viết `cout << (char)toupper(c)`.

```cpp
for (char &c : s) c = tolower(c);    // đổi cả xâu, nhớ dấu &
```

## Tách từ

```cpp
string line, word;
getline(cin, line);
stringstream ss(line);
vector<string> words;
while (ss >> word) words.push_back(word);   // tự bỏ dấu cách thừa
```

Tách theo dấu phẩy thì dùng `getline` lần nữa:

```cpp
stringstream ss(line);
string part;
while (getline(ss, part, ',')) parts.push_back(part);
```

## Đếm chữ cái, đối xứng, so sánh

```cpp
int cnt[26] = {};
for (char c : s) cnt[c - 'a']++;     // chỉ khi s toàn chữ thường

bool palindrome = equal(s.begin(), s.begin() + s.size() / 2, s.rbegin());
```

So sánh `<` giữa hai xâu theo thứ tự từ điển: `"abc" < "abd"`, và `"10" < "9"`. Muốn so như số thì so độ dài trước, xem [số lớn](/wiki/so-lon/).

Hai xâu là đảo chữ của nhau khi sắp xếp xong thì bằng nhau.

## Nối xâu

`s += c` là $O(1)$. `s = s + c` chép cả xâu, lặp $10^5$ lần là $O(n^2)$. Thêm vào **đầu** xâu cũng chậm như vậy: hãy thêm vào cuối rồi `reverse` một lần.
