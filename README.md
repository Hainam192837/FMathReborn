<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="resources/logo/logo-dark.svg">
    <img src="resources/logo/logo.svg" alt="FMath" height="72">
  </picture>
</p>

Mã nguồn của [hnpct.io.vn](https://hnpct.io.vn), trang luyện lập trình và thi trực tuyến có máy chấm tự động. Repo gồm website (Django) và [FMath Code](client/README.md), chương trình làm bài trên Windows, macOS và Ubuntu.

FMath phát triển từ [TMath](https://github.com/nguyenductoandhv/tmath), còn TMath từ [DMOJ](https://github.com/DMOJ/online-judge). Vì vậy trong code còn nhiều tên cũ như thư mục `tmath/` hay các cài đặt `DMOJ_*`.

Đề bài, bộ test, lời giải và dữ liệu thành viên không nằm trong repo.

## Có gì

- **Bài tập:** lọc theo mức và chủ đề, lời giải của ban ra đề và của thành viên, tải đề và test lên từ trang web.
- **Chấm bài:** kết quả từng test hiện ngay khi chấm xong. Ngôn ngữ nộp được tùy máy chấm, có cả C++ Themis.
- **Cuộc thi:** thể thức ICPC, IOI, AtCoder, ECOO và mấy thể thức riêng, bảng xếp hạng, rating, thi lại sau khi kết thúc, xuất Excel, so bài giống nhau bằng MOSS (cần khóa API).
- **Cộng đồng:** tổ chức, bài viết, bình luận, yêu cầu hỗ trợ, trang Wiki về thuật toán và C++/Python, video cho thấy thuật toán chạy từng bước.
- **Tài khoản:** ảnh đại diện, biểu đồ rating, đăng nhập hai lớp bằng ứng dụng trên điện thoại, tạo nhiều tài khoản một lúc từ CSV.
- **Quản trị:** trang quản trị tiếng Việt, sáu bộ giao diện để chọn, trình quản lý database, sao lưu mỗi đêm và gửi qua Telegram.

## Công nghệ

| Phần | Dùng |
| --- | --- |
| Web | Python 3.12, Django 4.2, Jinja2 |
| Kết quả tức thì | Django Channels, Daphne |
| Việc chạy nền | Celery |
| Dữ liệu | MariaDB (hoặc MySQL), Redis |
| Giao diện | Tailwind CSS 4, jQuery |
| Trang quản trị | Django admin, Grappelli |
| Máy chấm | [`vnoj/judge-tiervnoj`](https://hub.docker.com/r/vnoj/judge-tiervnoj), chạy bằng Docker |
| FMath Code | Tauri 2 (Rust), JavaScript |

## Thư mục

| Đường dẫn | Nội dung |
| --- | --- |
| `tmath/` | Cài đặt Django, địa chỉ trang, ASGI/WSGI, Celery |
| `judge/` | Phần chính: models, views, API, trang quản trị, thể thức thi |
| `judge/bridge/` | Cầu nối giữa website và máy chấm |
| `judge/consumers/` | WebSocket báo kết quả chấm |
| `templates/` | Giao diện HTML |
| `resources/` | CSS, JavaScript, font, logo, biểu tượng; các bộ giao diện ở `resources/themes/` |
| `wiki/` | Bản đầu tiên của các bài Wiki |
| `locale/` | Bản dịch tiếng Việt |
| `client/` | FMath Code |
| `deploy/clone/` | Các lệnh `fmath-*` để sao lưu, bảo trì và chuyển máy chủ |
| `tmpdata/` | Bộ test và log, không lên git |

## Chạy trên máy mình

Các bước dưới đây dành cho Ubuntu 24.04.

### 1. Cài phần mềm

```bash
sudo apt update && sudo apt install -y git gcc g++ make pkg-config gettext python3-dev python3-venv default-libmysqlclient-dev libxml2-dev libxslt1-dev zlib1g-dev mariadb-server redis-server
```

### 2. Lấy code và cài thư viện

```bash
git clone --recurse-submodules https://github.com/Hainam192837/FMathReborn.git FMath && cd FMath
```

```bash
python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.lock.txt
```

`requirements.lock.txt` ghi đúng phiên bản đang chạy trên hnpct.io.vn. `requirements.txt` không ghi phiên bản cụ thể, dùng khi muốn thử bản mới hơn.

Các lệnh `python`, `celery` từ đây trở đi chạy trong thư mục `FMath`, sau khi đã `source .venv/bin/activate`.

### 3. Tạo database

Mở MariaDB bằng `sudo mariadb` rồi chạy:

```sql
CREATE DATABASE dmoj DEFAULT CHARACTER SET utf8mb4 DEFAULT COLLATE utf8mb4_general_ci;
CREATE USER 'fmath'@'localhost' IDENTIFIED BY 'MẬT_KHẨU';
GRANT ALL PRIVILEGES ON dmoj.* TO 'fmath'@'localhost';
```

### 4. Cài đặt riêng của máy

`tmath/local_settings.py` nằm trong git và là cài đặt của hnpct.io.vn. Mật khẩu, khóa và những gì chỉ đúng với máy của bạn để trong `tmath/secret_settings.py`. File này không lên git, được đọc sau cùng nên ghi đè được `local_settings.py`, và thiếu nó thì site không khởi động.

```bash
cp tmath/secret_settings.py.example tmath/secret_settings.py
```

Điền ba khóa `SECRET_KEY`, `EVENT_DAEMON_SUBMISSION_KEY`, `DMOJ_API_JWT_SECRET_KEY` bằng ba chuỗi ngẫu nhiên khác nhau (đầu file có lệnh tạo), rồi thêm vào cuối file:

```python
DEBUG = True
DATABASES['default'].update(USER='fmath', PASSWORD='MẬT_KHẨU')
STATIC_ROOT = BASE_DIR / 'static'
MEDIA_ROOT = BASE_DIR / 'media'
DMOJ_PROBLEM_DATA_ROOT = BASE_DIR / 'tmpdata' / 'problems'
LOGGING['handlers']['bridge']['filename'] = BASE_DIR / 'tmpdata' / 'logs' / 'bridge.txt'
BRIDGED_JUDGE_ADDRESS = [('localhost', 9999)]
CSRF_COOKIE_SECURE = False
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'  # in email ra màn hình thay vì gửi
```

Còn hai dòng ở cuối `tmath/settings.py` phải sửa tại chỗ, nếu không thì đăng nhập ở `localhost` sẽ không giữ được. Đừng commit thay đổi này:

```python
SESSION_COOKIE_DOMAIN = None
SESSION_COOKIE_SECURE = False
```

### 5. Tạo bảng và dữ liệu ban đầu

```bash
python manage.py migrate
```

```bash
python manage.py loaddata navbar language_small
```

```bash
python manage.py load_wiki
```

```bash
python manage.py compilemessages && python manage.py compilejsi18n
```

`language_small` có 19 ngôn ngữ thường dùng, muốn đủ thì thay bằng `language_all`. `load_wiki` đưa các bài trong `wiki/` lên trang Wiki. Từ đó bài được sửa trong trang quản trị, nên lệnh này bỏ qua những bài đã có; thêm `--overwrite` thì bản trên web bị ghi đè.

### 6. Tạo tài khoản quản trị

```bash
python manage.py adduser TÊN EMAIL MẬT_KHẨU --superuser --staff
```

Đừng dùng `createsuperuser`: lệnh đó không tạo hồ sơ thành viên, nên đăng nhập xong trang nào cũng báo lỗi 500.

Trang quản lý database, sao lưu Telegram và cài đặt hệ thống chỉ mở cho tài khoản có thêm quyền `super_admin`:

```bash
python manage.py shell -c "from judge.models import Profile; Profile.objects.filter(user__username='TÊN').update(super_admin=True)"
```

### 7. Chạy

```bash
python manage.py runserver
```

Mở <http://localhost:8000>. Tên miền dùng trong email và sitemap được sửa ở mục **Tên miền** trong trang quản trị.

Những phần sau chạy riêng, mỗi phần một cửa sổ terminal:

| Phần | Lệnh | Cần khi |
| --- | --- | --- |
| Việc nền | `celery -A tmath worker -l info` | chấm lại nhiều bài, tính rating, xuất dữ liệu |
| Cầu nối máy chấm | `python manage.py runbridged` | nộp và chấm bài |
| WebSocket | `daphne -p 8001 tmath.asgi:application` | kết quả tự cập nhật; cần nginx chuyển `/ws/` sang cổng này |

## Nối máy chấm

1. Đặt tên và khóa cho máy chấm, rồi thêm vào website:

   ```bash
   python manage.py addjudge may-cham-1 KHÓA
   ```

2. Ghi đúng tên và khóa đó vào file `tmpdata/judge.yml` (thư mục này không lên git):

   ```yaml
   id: may-cham-1
   key: "KHÓA"
   problem_storage_globs:
     - /problems/*
   ```

3. Khi `runbridged` đang chạy, bật máy chấm từ thư mục `FMath`. Image nặng khoảng 7 GB sau khi giải nén.

   ```bash
   mkdir -p tmpdata/problems && sudo docker run -d --name fmath-judge --network host --cap-add SYS_PTRACE -v "$PWD/tmpdata/problems:/problems:ro" -v "$PWD/tmpdata/judge.yml:/etc/judge.yml:ro" vnoj/judge-tiervnoj:latest run -p 9999 -c /etc/judge.yml localhost
   ```

Máy chấm tự thử từng ngôn ngữ mất khoảng một phút rồi mới hiện là đang bật ở trang `/status/`. Bộ test của mỗi bài nằm trong `tmpdata/problems/<mã bài>/`, thường được tải lên từ trang web.

## Sửa giao diện và bản dịch

`resources/full_style.css` được dựng từ `resources/main.css` và nằm sẵn trong git. Chỉ cần dựng lại khi sửa CSS hoặc dùng class Tailwind mới trong template. Cần Node.js 20 trở lên:

```bash
npm ci && npx @tailwindcss/cli -i resources/main.css -o resources/full_style.css --minify
```

Bản dịch nằm trong `locale/vi/LC_MESSAGES/`. Sửa xong chạy lại `compilemessages` và `compilejsi18n`.

## Kiểm tra code

GitHub Actions chạy ba việc mỗi lần push: `ruff check .`, test của website và dựng CSS. Muốn chạy test trên máy mình thì dùng một bản clone riêng, vì cách này thay `tmath/local_settings.py`:

```bash
cp .ci.settings.py tmath/local_settings.py && python manage.py test judge
```

Test dùng MariaDB/MySQL với tài khoản `root`, mật khẩu `root`. Đừng chạy trong thư mục của site đang hoạt động.

## API

| Địa chỉ | Dùng để | Xác thực |
| --- | --- | --- |
| `/api/v3/` | FMath Code và các ứng dụng mới | JWT |
| `/api/app/v2/`, `/api/app/` | ứng dụng thi đời trước | JWT |
| `/api/v2/` | đọc dữ liệu công khai | không cần, riêng chi tiết bài nộp phải đăng nhập trên web |
| `/api/` | bản đầu tiên của API đọc dữ liệu | không cần |

API v3 có trang thử tại [/api/v3/docs](https://hnpct.io.vn/api/v3/docs) và tài liệu trong [judge/views/api/v3/README.md](judge/views/api/v3/README.md). Tài liệu của `/api/app/v2/` là [api_app_v2.md](judge/views/api/api_app_v2.md); địa chỉ gốc ghi trong đó thiếu phần `/api` ở đầu.

## FMath Code

Đọc đề, viết code, chạy thử với test mẫu và nộp bài trong một cửa sổ. Tải ở [hnpct.io.vn/download](https://hnpct.io.vn/download/). Cách dựng và ra bản mới nằm trong [client/README.md](client/README.md).

## Máy chủ hnpct.io.vn

Site chạy từ `/home/ubuntu/FMath`, nginx đứng trước, bốn dịch vụ systemd phía sau:

| Dịch vụ | Chạy |
| --- | --- |
| `fmath-web` | website, uWSGI với `uwsgi.ini` |
| `fmath-ws` | WebSocket, Daphne ở cổng 8001 |
| `fmath-celery` | việc nền |
| `fmath-bridge` | cầu nối máy chấm |

nginx chuyển `/ws/` sang Daphne và mọi trang khác sang uWSGI, còn những thư mục này thì tự phục vụ:

| Địa chỉ | Thư mục |
| --- | --- |
| `/static/` | `/var/www/fmath/static/` |
| `/martor/` | `/var/www/fmath/media/martor/`, ảnh chèn trong bài viết |
| `/avatars/` | `/var/www/fmath/media/avatars/`, ảnh đại diện |
| `/video-files/` | `/var/www/fmath/media/videos/`, video giải thích thuật toán và ảnh bìa của chúng |

### Đưa code mới lên

```bash
.venv/bin/python manage.py migrate
```

```bash
.venv/bin/python manage.py collectstatic --noinput
```

```bash
sudo systemctl restart fmath-web fmath-ws fmath-celery fmath-bridge
```

- Đừng thêm `--clear` vào `collectstatic`: trên máy chủ này, vài thư viện chỉ có trong `/var/www/fmath/static`.
- Khởi động lại `fmath-bridge` lúc đang có bài chấm thì những bài đó thành lỗi hệ thống (IE). Chỉ sửa giao diện thì khởi động lại `fmath-web` là đủ.

### Đăng nhập hai lớp

Thành viên tự bật ở trang sửa hồ sơ. Mỗi lần đăng nhập, ngoài mật khẩu còn cần mã 6 số trong ứng dụng như Google Authenticator, hoặc một mã dự phòng. Sai 5 lần thì phải chờ 15 phút. Các API đăng nhập cũng đòi mã này.

Ai mất cả điện thoại lẫn mã dự phòng thì quản trị viên tắt giúp ở mục **Hồ sơ** trong trang quản trị. Không ai vào được trang quản trị thì chạy trên máy chủ:

```bash
.venv/bin/python manage.py disable_2fa TÊN
```

Khóa của ứng dụng được mã hóa bằng `SECRET_KEY`. Đổi `SECRET_KEY` thì mọi mã đều hết tác dụng, phải tắt rồi bật lại.

### Dump và khôi phục database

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

Để luôn có một bản ở ngoài máy chủ, cho bot Telegram gửi bản dump đó đi trong một file zip có mật khẩu. Đăng nhập bằng tài khoản `super_admin`, mở **Sao lưu qua Telegram** trong trang quản trị:

1. Trên Telegram, nhắn `/newbot` cho `@BotFather`, làm theo rồi dán token vào trang.
2. Mở bot vừa tạo và bấm **Start**. Quay lại trang, bấm **Tìm chat** rồi chọn chat của mình.
3. Đặt mật khẩu cho file zip và ghi lại ở nơi khác. Thiếu mật khẩu thì không ai mở được file.
4. Bật **Gửi mỗi đêm** rồi bấm **Lưu rồi gửi thử**.

File zip mã hóa AES-256: mở bằng 7-Zip, WinRAR hoặc `bsdtar -xf FILE.zip`, còn lệnh `unzip` không mở được. Bên trong là file `.sql.gz` dùng được với `fmath-dump --khoi-phuc`. Bot Telegram chỉ gửi được file tối đa 50 MB; đêm nào không gửi được, trang quản trị ghi rõ lý do.

### Đóng site để bảo trì

```bash
sudo fmath-bao-tri bat
```

```bash
sudo fmath-bao-tri tat
```

`bat` tắt web, ai vào site cũng thấy trang "FMath đang bảo trì" theo bộ giao diện đang dùng. Bài đang chấm được chấm xong rồi web mới tắt. `tat` bật web lại, khách vào được ngay khi site trả lời. Không ghi gì phía sau thì lệnh chỉ báo site đang mở hay đóng. Trang bảo trì là `templates/maintenance.html`.

### Chuyển sang máy chủ khác

Trên máy đang chạy site:

```bash
sudo fmath-clone
```

Lệnh này in ra một dòng `curl … | sudo bash -s -- …`. Dán dòng đó vào máy mới (Ubuntu cùng phiên bản, Intel/AMD 64-bit) và chờ khoảng 10 phút. Máy mới tự cài phần mềm, nhận toàn bộ dữ liệu, bật site cùng máy chấm rồi tự kiểm tra. Cuối cùng chỉ còn sửa bản ghi DNS sang IP của máy mới.

- **Trong lúc chuyển:** từ khi máy mới bắt đầu chép, web ở máy cũ tắt và khách thấy trang "FMath đang bảo trì", nên không sót bài nộp nào. Chép xong thì trang đó vẫn hiện cho tới khi bạn đổi DNS. Máy mới gặp lỗi, hoặc bạn hủy, thì site ở máy cũ tự mở lại.
- **Muốn quay về máy cũ sau khi đã chép xong:** chạy `sudo fmath-bao-tri tat` trên máy cũ. Những gì khách đã làm ở máy mới thì không có ở máy cũ.
- **Chép thử:** dùng `sudo fmath-clone --khong-dong-site`. Site ở máy cũ vẫn mở, nhưng những gì khách làm sau lúc dump database sẽ không có ở máy mới.
- **Được chép:** cả thư mục code (kể cả `.git`, bộ test, cài đặt và mật khẩu), database, ảnh, chứng chỉ HTTPS, cấu hình nginx và systemd, container máy chấm.
- **Không được chép:** khóa SSH dùng để push lên GitHub, log của nginx, các bản dump cũ trong `/home/ubuntu/fmath-db`, và những dịch vụ không thuộc FMath trên máy cũ.
- **Bị ngắt giữa chừng:** dán lại đúng lệnh cũ, những phần đã nhận xong không phải tải lại. Nếu `curl` báo lỗi 404 thì lệnh đã hết hạn, chạy lại `sudo fmath-clone` để lấy lệnh mới.
- **Chép lại lần nữa:** máy mới hỏi trước khi thay, và giữ bản đang có trong `/home/ubuntu` và `/var/www`.

Bản dump lúc đóng site được giữ lại trong `/home/ubuntu/fmath-db` trên máy cũ. Địa chỉ tải chỉ tồn tại trong lúc `fmath-clone` chạy và dữ liệu được mã hóa bằng khóa nằm trong dòng lệnh, nên đừng gửi dòng lệnh đó cho ai.

### Cài các lệnh `fmath-*`

Code nằm ở `deploy/clone/`, viết cho máy chủ có site ở `/home/ubuntu/FMath`, bốn dịch vụ `fmath-*` ở trên và máy chấm chạy bằng Docker. Máy được chuyển tới bằng `fmath-clone` đã có sẵn các lệnh này. Với máy khác, thêm dòng `include /etc/nginx/fmath-clone*.conf;` vào khối `server` cổng 443 của nginx rồi chạy:

```bash
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_clone.py /usr/local/bin/fmath-clone
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_dump.py /usr/local/bin/fmath-dump
sudo ln -sfn /home/ubuntu/FMath/deploy/clone/fmath_bao_tri.py /usr/local/bin/fmath-bao-tri
sudo cp /home/ubuntu/FMath/deploy/clone/fmath-dump.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now fmath-dump.timer
```

## Giấy phép

[GNU AGPL v3](LICENSE), giống DMOJ. Ai chạy một bản đã sửa cho người khác dùng qua mạng thì phải cho họ lấy mã nguồn của bản đó.
