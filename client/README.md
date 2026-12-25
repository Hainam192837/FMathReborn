# FMath Code

Chương trình trên máy tính để làm bài FMath: đọc đề, viết code, chạy thử với test mẫu và nộp bài trong một cửa sổ.
Chạy trên Windows 10/11, macOS 13.3 trở lên và Ubuntu 22.04 trở lên. Tải ở <https://hnpct.io.vn/download/>.

## Làm được gì

- **Bài tập:** tìm và lọc bài, đọc đề có công thức. Đề đã mở thì không có mạng vẫn đọc được.
- **Viết code:** nhiều bản nháp cho một bài, tự lưu trên máy. Nộp được mọi ngôn ngữ mà máy chấm có.
- **Chạy thử (F9):** biên dịch trên máy và so với test mẫu, thêm được test của mình. Có báo quá thời gian, quá bộ nhớ,
  chỉ ra dòng in sai và dòng bị lỗi biên dịch. C++ Themis được dịch như trên máy chấm: C++14, có `THEMIS` và không có
  `ONLINE_JUDGE`.
- **Đối chiếu:** sinh test ngẫu nhiên, chạy bài làm cạnh một bài chậm nhưng chắc đúng để tìm test làm bài sai.
- **Nộp bài (Ctrl + Enter):** xem từng test ngay khi chấm xong.
- **Cuộc thi:** vào thi là mở thẳng đề bài bên cạnh chỗ viết code, các bài khác nằm ở hàng ô phía trên. Cả menu chỉ còn
  cuộc thi đó: đề bài, bài nộp và bảng xếp hạng của nó. Bảng xếp hạng tự cập nhật, có điểm, giờ và số lần sai từng bài.
  Bài thi trên client (`is_exam_contest`) mở toàn màn hình.
- **Tài khoản:** số bài đã giải, điểm, biểu đồ rating qua từng cuộc thi.
- **Công cụ:** bảng nháp, vẽ đồ thị, bảng ASCII. Không cần đăng nhập. Không có công cụ nào tính hộ đáp án.
- **Cài đặt:** sáng tối, bộ màu, font và cỡ chữ cho đề bài và cho code, trình biên dịch (có kiểm tra máy chạy được C++11
  đến C++20 và C++ Themis hay không).

Chạy thử cần trình biên dịch có sẵn trên máy: `g++` trên Ubuntu; Code::Blocks (bản kèm MinGW), MSYS2 hoặc Dev-C++ trên
Windows; `xcode-select --install` trên macOS. Phần Cài đặt chỉ ra máy đang có gì và thiếu thì cài ở đâu. Nộp bài thì
không cần.

Trình biên dịch của Apple không có `bits/stdc++.h`, nên client đưa kèm một file cùng tên. Cần `pb_ds` thì cài GCC của
Homebrew (`brew install gcc`), client sẽ dùng nó trước.

## Cách làm

- `src-tauri/`: phần lõi bằng Rust với [Tauri](https://tauri.app). Đăng nhập, gọi API, chạy code, lưu nháp.
- `ui/`: giao diện, JavaScript thuần, không cần bước dựng. Trang không gọi mạng được, mọi thứ đi qua phần lõi.
- `ui/vendor/`: Monaco, KaTeX, cùng font, màu và logo lấy từ `resources/` của website. Do `npm run vendor` tạo ra.

Client nói chuyện với `/api/v3/client/…` của website, xem `judge/views/api/v3/README.md`. Mật khẩu không được lưu lại,
chỉ lưu mã gia hạn đăng nhập (trên Windows được mã hóa bằng DPAPI, trên macOS và Linux chỉ chủ máy đọc được).

Đề bài và dữ liệu từ mạng không được tin: đề được vẽ lại từ danh sách thẻ cho phép. Code chạy thử là code của chính
người dùng, chạy với quyền của họ, chỉ có giới hạn thời gian, bộ nhớ và lượng in ra.

## Dựng

Cần Node 22, Rust 1.89 trở lên. Trên Ubuntu cần thêm `libwebkit2gtk-4.1-dev build-essential`.

```bash
npm ci && npm run vendor
```

Ubuntu, ra file `.deb`:

```bash
cargo build --release --features custom-protocol --manifest-path src-tauri/Cargo.toml && packaging/deb.sh src-tauri/target/release/fmath-code out
```

Windows, ra bộ cài trong `src-tauri/target/release/bundle/nsis`:

```bash
npm run build
```

macOS, ra file `.dmg` cho cả chip Apple lẫn Intel trong `src-tauri/target/universal-apple-darwin/release/bundle/dmg`:

```bash
rustup target add aarch64-apple-darwin x86_64-apple-darwin && npm run build -- --target universal-apple-darwin
```

Chạy với website ở máy mình: đặt `FMATH_CODE_SERVER=http://127.0.0.1:8000`. Muốn để dữ liệu chỗ khác thì đặt
`FMATH_CODE_DATA`.

## Thử

`cargo test` thử phần lõi. `tests/app.mjs` điều khiển chương trình thật qua WebDriver, với một website giả. macOS không có
WebDriver cho chương trình ngoài Safari, nên ở đó bản thử được dựng với `--features driver`, còn bản cho người dùng chỉ
được mở lên bằng `tests/opens.mjs`. GitHub Actions chạy tất cả trên Ubuntu, Windows và macOS mỗi khi thư mục này đổi.

## Ra bản mới

1. Sửa `version` trong `src-tauri/Cargo.toml` (chạy `cargo check` một lần cho `Cargo.lock` đổi theo) và dòng "Mới trong
   bản này" ở `packaging/release.md`.
2. Đẩy lên `main`. Khi cả ba hệ thử xong, GitHub Actions tự tạo bản phát hành `client-<version>` có đủ file cài. Bản đã
   phát hành thì không bị ghi đè. GitHub hết máy Mac thì vào mục Actions bấm chạy lại.
3. Có bản phát hành rồi mới sửa `LATEST` trong `judge/client_app.py` của website, vì trang /download lấy số này để ra
   link tải. `OLDEST` là bản cũ nhất còn dùng được. Client cũ sẽ tự báo có bản mới.
