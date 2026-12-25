# TMath Coding Platform

Đây là codebase của nền tảng `TMath`, một hệ thống luyện tập lập trình và tổ chức kỳ thi trực tuyến xây trên Django.

Repo này xuất phát từ nhánh DMOJ trước đây nhưng hiện đã được chỉnh sửa theo nhu cầu vận hành riêng của TMath: branding mới, cấu hình mới, giao diện quản trị riêng, API riêng, websocket realtime, import/export dữ liệu và nhiều luồng quản trị nội bộ. README này mô tả trạng thái hiện tại của dự án, không còn xem đây là repo DMOJ upstream.

## Tính năng chính

- Quản lý bài tập lập trình, test data, editorial và lời giải công khai.
- Tổ chức contest với nhiều format, bảng xếp hạng, virtual participation, MOSS và export Excel.
- Chấm bài qua bridge kết nối tới judge server bên ngoài.
- Theo dõi submission realtime qua Django Channels + Redis.
- Quản lý người dùng, tổ chức, ticket hỗ trợ, blog và navigation động.
- Hỗ trợ 2FA với TOTP và WebAuthn.
- Có API đọc dữ liệu contest, problem, submission, organization và user.
- Có các luồng tạo hàng loạt tài khoản từ form hoặc CSV.
- Có các model phục vụ curriculum/course và các extension nội bộ khác của TMath.

## Stack hiện tại

- Backend: Django 4.x
- Async/realtime: Django Channels, channels-redis
- Queue/background jobs: Celery
- Database: MariaDB/MySQL
- Cache/broker/channel layer: Redis
- Frontend assets: Tailwind CSS 4
- Markdown editor: Martor
- Admin: Django admin + Grappelli

## Cấu trúc thư mục

- `tmath/`: cấu hình Django, ASGI/WSGI, Celery, URL routing.
- `judge/`: app chính chứa models, views, bridge, API, tasks, admin.
- `templates/`: giao diện người dùng và admin.
- `resources/`: CSS, JS, assets tĩnh, submodule frontend.
- `wiki/`: các bài viết ban đầu của trang Wiki, dạng Markdown.
- `tempdata/`: static/media/cache/problem data khi chạy local.
- `.devcontainer/`: môi trường dev bằng container.

## Dịch vụ phụ thuộc

Để chạy đầy đủ hệ thống, cần ít nhất:

- MariaDB hoặc MySQL
- Redis
- Python 3.12
- Node.js 22 và npm/pnpm
- Một judge server tương thích để nhận job chấm qua bridge


## Thiết lập môi trường local

### 1. Cài dependency hệ điều hành

Ví dụ trên Ubuntu/Debian:

```bash
sudo apt update
sudo apt install -y \
  git curl ca-certificates gnupg \
  gcc g++ make pkg-config gettext \
  python3 python3-dev python3-venv \
  default-libmysqlclient-dev \
  libxml2-dev libxslt1-dev zlib1g-dev \
  mariadb-server redis-server
```

Cài Node.js 22 hoặc phiên bản tương thích với repo.

### 2. Clone repo và submodule

```bash
git clone <repo-url> tmath
cd tmath
git submodule update --init --recursive
```

### 3. Tạo virtualenv và cài Python packages

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install mysqlclient
pip install -r requirements.txt
```

### 4. Cài package frontend

```bash
npm install
```

### 5. Chuẩn bị database và Redis

Tạo database ví dụ:

```sql
CREATE DATABASE dmoj DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_general_ci;
```

Sau đó chỉnh `tmath/local_settings.py` cho đúng:

- `DATABASES`
- `CACHES` (dùng Redis, đừng dùng `LocMemCache` khi chạy nhiều process: mỗi process sẽ giữ một bản riêng)
- `CELERY_BROKER_URL`
- `CELERY_RESULT_BACKEND`
- `CHANNEL_LAYERS`
- `SITE_FULL_URL`, `ALLOWED_HOSTS`, email, SSL và các đường dẫn cache/media

Mật khẩu, khoá và địa chỉ email để riêng trong `tmath/secret_settings.py`. File này không lên git, và thiếu nó thì site không khởi động. Tạo từ file mẫu rồi điền vào:

```bash
cp tmath/secret_settings.py.example tmath/secret_settings.py
```

### 6. Build static assets

Repo đang dùng file nguồn `resources/main.css` để sinh ra `resources/full_style.css`:

```bash
npx @tailwindcss/cli -i resources/main.css -o resources/full_style.css
python manage.py collectstatic --noinput
python manage.py compilemessages
python manage.py compilejsi18n
```

### 7. Migrate database

```bash
python manage.py migrate
python manage.py load_wiki
```

`load_wiki` đưa các bài trong thư mục `wiki/` lên trang Wiki. Từ đó bài được sửa trong trang quản trị, nên bài nào đã có trên web thì lệnh này để nguyên. Thêm `--overwrite` nếu muốn ghi đè bằng bản trong thư mục.

### 8. Tạo tài khoản quản trị

```bash
python manage.py createsuperuser
```

## Chạy local

### Web app

```bash
python manage.py runserver
```

### Celery worker

```bash
celery -A tmath worker -l info
```

### Bridge nhận kết quả từ judge

```bash
python manage.py runbridged
```

Nếu dùng websocket/realtime đầy đủ trong môi trường riêng, cần chạy ASGI server phù hợp, ví dụ Daphne/Uvicorn cho `tmath.asgi:application`.


## API và realtime

- API v1/v2 nằm trong `judge/views/api/`.
- ASGI entrypoint: `tmath/asgi.py`
- Celery app: `tmath/celery.py`
- Judge bridge: `judge/bridge/`
- Websocket consumers: `judge/consumers/`

## Dump và khôi phục database

```bash
sudo fmath-dump
```

Lệnh này ghi toàn bộ database ra một file `.sql.gz` trong `/home/ubuntu/fmath-db`, site vẫn chạy bình thường. File có email và mật khẩu đã mã hóa của thành viên nên chỉ `root` và `ubuntu` đọc được. Bộ test, ảnh và `tmath/secret_settings.py` không nằm trong database, cần sao lưu riêng.

Thay database đang có bằng một bản dump:

```bash
sudo fmath-dump --khoi-phuc /home/ubuntu/fmath-db/TÊN_FILE.sql.gz
```

Lệnh hỏi lại trước khi làm. Site đóng trong lúc nạp, database đang có được dump lại trước, và tự trở về như cũ nếu file không nạp được.

### Dump mỗi đêm và gửi qua Telegram

`fmath-dump.timer` dump database lúc 3 giờ sáng mỗi ngày và giữ 30 bản mới nhất. Những bản dump chạy tay thì không tự xóa.

Để luôn có một bản ở ngoài máy chủ, cho bot Telegram gửi bản dump đó đi trong một file zip có mật khẩu. Đăng nhập bằng tài khoản superuser, mở **Sao lưu qua Telegram** trong trang quản trị:

1. Trên Telegram, nhắn `/newbot` cho `@BotFather`, làm theo rồi dán token vào trang.
2. Mở bot vừa tạo và bấm **Start**. Quay lại trang, bấm **Tìm chat** rồi chọn chat của mình.
3. Đặt mật khẩu cho file zip và ghi lại ở nơi khác. Thiếu mật khẩu thì không ai mở được file.
4. Bật **Gửi mỗi đêm** rồi bấm **Lưu rồi gửi thử**.

File zip mã hóa AES-256: mở bằng 7-Zip, WinRAR hoặc `bsdtar -xf FILE.zip`, còn lệnh `unzip` không mở được. Bên trong là file `.sql.gz` dùng được với `fmath-dump --khoi-phuc`. Bot Telegram chỉ gửi được file tối đa 50 MB; đêm nào không gửi được, trang quản trị ghi rõ lý do.

## Đóng site để bảo trì

```bash
sudo fmath-bao-tri bat
sudo fmath-bao-tri tat
```

`bat` tắt web, ai vào site cũng thấy trang "FMath đang bảo trì" theo theme đang dùng. Bài đang chấm được chấm xong rồi web mới tắt. `tat` bật web lại, khách vào được ngay khi site trả lời. Không ghi gì phía sau thì lệnh chỉ báo site đang mở hay đóng. Trang bảo trì là `templates/maintenance.html`.

## Chuyển sang máy chủ khác

Trên máy đang chạy site:

```bash
sudo fmath-clone
```

Lệnh này in ra một dòng `curl … | sudo bash -s -- …`. Dán dòng đó vào máy mới (Ubuntu cùng phiên bản, Intel/AMD 64-bit) và chờ khoảng 10 phút. Máy mới tự cài phần mềm, nhận toàn bộ dữ liệu, bật site cùng máy chấm rồi tự kiểm tra. Cuối cùng chỉ còn sửa bản ghi DNS sang IP của máy mới.

- **Trong lúc chuyển:** từ khi máy mới bắt đầu chép, web ở máy cũ tắt và khách thấy trang "FMath đang bảo trì", nên không sót bài nộp nào. Chép xong thì trang đó vẫn hiện cho tới khi bạn đổi DNS. Máy mới gặp lỗi, hoặc bạn hủy, thì site ở máy cũ tự mở lại.
- **Muốn quay về máy cũ sau khi đã chép xong:** chạy `sudo fmath-bao-tri tat` trên máy cũ. Những gì khách đã làm ở máy mới thì không có ở máy cũ.
- **Chép thử:** dùng `sudo fmath-clone --khong-dong-site`. Site ở máy cũ vẫn mở, nhưng những gì khách làm sau lúc dump database sẽ không có ở máy mới.
- **Được chép:** cả thư mục code (kể cả `.git`, bộ test, cấu hình và mật khẩu), database, ảnh, chứng chỉ HTTPS, cấu hình nginx và systemd, container máy chấm.
- **Không được chép:** khóa SSH dùng để push lên GitHub, log của nginx, các bản dump cũ trong `/home/ubuntu/fmath-db`, và những dịch vụ không thuộc FMath trên máy cũ.
- **Bị ngắt giữa chừng:** dán lại đúng lệnh cũ, những phần đã nhận xong không phải tải lại. Nếu `curl` báo lỗi 404 thì lệnh đã hết hạn, chạy lại `sudo fmath-clone` để lấy lệnh mới.
- **Chép lại lần nữa:** máy mới hỏi trước khi thay, và giữ bản đang có trong `/home/ubuntu` và `/var/www`.

Bản dump lúc đóng site được giữ lại trong `/home/ubuntu/fmath-db` trên máy cũ. Địa chỉ tải chỉ tồn tại trong lúc `fmath-clone` chạy và dữ liệu được mã hóa bằng khóa nằm trong dòng lệnh, nên đừng gửi dòng lệnh đó cho ai.

## Cài các lệnh `fmath-*`

Code nằm ở `deploy/clone/`, viết cho máy chủ có site ở `/home/ubuntu/FMath`, các dịch vụ systemd `fmath-*` và máy chấm chạy bằng Docker. Máy được chuyển tới bằng `fmath-clone` đã có sẵn các lệnh này. Với máy khác, thêm dòng `include /etc/nginx/fmath-clone*.conf;` vào khối `server` cổng 443 của nginx rồi chạy:

```bash
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_clone.py /usr/local/bin/fmath-clone
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_dump.py /usr/local/bin/fmath-dump
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_bao_tri.py /usr/local/bin/fmath-bao-tri
sudo cp /home/ubuntu/FMath/deploy/clone/fmath-dump.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fmath-dump.timer
```

## Gợi ý vận hành production

- Tách `local_settings.py` thành template không chứa secret.
- Đưa secret sang biến môi trường hoặc secret manager.
- Chạy web bằng Gunicorn/Uvicorn/Daphne sau reverse proxy Nginx.
- Chạy riêng các process: web, celery worker, bridge, websocket server.
- Cấu hình lại Redis/MySQL theo hạ tầng thật, không dùng `host.docker.internal`.
- Kiểm tra lại static/media path trong `tempdata/` trước khi triển khai lâu dài.
- Cho Nginx phục vụ `/avatars/` từ `MEDIA_ROOT/avatars/`, đó là ảnh đại diện mà thành viên tải lên.

## Dev Container

Repo có sẵn `.devcontainer/` để dựng môi trường phát triển với Python 3.12 và Node.js 22. Container này chỉ chuẩn bị toolchain; database, Redis và judge server vẫn cần được cung cấp riêng.

## Ghi chú

- Nhiều comment, tên biến và một số setting vẫn còn dấu vết lịch sử từ DMOJ. Điều đó phản ánh nguồn gốc codebase, không phải định danh sản phẩm hiện tại.
- Nếu muốn biến repo này thành một bản phân phối sạch cho production hoặc public open source, nên ưu tiên dọn secret, tách cấu hình mẫu và cập nhật thêm tài liệu deploy.
# fmath
