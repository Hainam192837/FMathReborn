#!/usr/bin/python3 -IB
"""Copy this FMath server to another machine.

`sudo fmath-clone` on the server that has the data prints one command. Pasted into a fresh Ubuntu
machine, that command runs install.sh (next to this file): it installs what the site needs, fetches
everything from here and starts the site there.

The site on this machine is closed for the time of the move: as soon as the new machine starts to
copy, visitors get the page "FMath đang bảo trì", so that nothing they do can get lost. It opens again
by itself if the move fails, and stays closed if it works, until the domain points to the new machine.

What protects the data on its way:
- The address exists only while this program runs, and part of it is random.
- Everything is encrypted with a key that is only in the printed command. The key itself is never
  sent, so neither a proxy in between nor a log gets to see it.
- The first machine that uses the command is the only one that can.
"""

import argparse
import contextlib
import hashlib
import hmac
import json
import os
import queue
import re
import secrets
import shlex
import shutil
import signal
import socketserver
import string
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fmath_server as server
from fmath_server import APP, COPIES, OWNER, RUN, SITE, WWW, Failure, run, say, sql

JUDGE = "fmath-judge"
NGINX = Path("/etc/nginx/fmath-clone.conf")
INSTALLER = Path(__file__).resolve().with_name("install.sh")
SILENCE = 3600  # give up on a new machine after this many seconds without a word,
SILENCE_WHILE_CLOSED = 600  # and sooner while visitors only get the maintenance page


def random_text(length):
    return "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(length))


def digest(purpose, key):
    return hashlib.sha256(f"{purpose}:{key}".encode()).hexdigest()


def megabytes(path, *excluded):
    return int(run("du", "-sm", *(f"--exclude={name}" for name in excluded), path).split()[0])


def release():
    return re.search(r'^VERSION_ID="?([^"\n]+)', Path("/etc/os-release").read_text(), re.M)[1]


def grants(user):
    """Statements that make the site's database accounts, with the passwords they have here."""
    lines = []
    for host in sql(f"select host from mysql.user where user = '{user}'").split():
        account = f"'{user}'@'{host}'"
        lines.append(sql(f"show create user {account}").strip().replace("CREATE USER", "CREATE OR REPLACE USER", 1))
        lines += sql(f"show grants for {account}").splitlines()
    return "".join(f"{line};\n" for line in lines)


def count_query(name):
    """One query that counts the rows of every table, to compare both sides with."""
    tables = sql(
        "select table_name from information_schema.tables"
        f" where table_schema = '{name}' and table_type = 'BASE TABLE' order by 1"
    ).split()
    return " union all ".join(f"select '{t}', count(*) from `{name}`.`{t}`" for t in tables) + ";\n"


def libraries():
    """Ubuntu packages with the shared libraries that the Python environment is linked to."""
    find = "find \"$1\" -type f \\( -name '*.so*' -o -path '*/bin/uwsgi' \\) -print0"
    linked = run(
        *("runuser", "-u", OWNER, "--", "sh", "-c", f"{find} | xargs -0 -n 50 ldd 2>/dev/null; true"),
        *("sh", APP / ".venv"),
    )
    paths = {os.path.realpath(path) for path in re.findall(r"=> (/\S+)", linked)}
    paths = {path for path in paths if not path.startswith(str(APP))}
    # dpkg may know a library by its path from before /lib moved into /usr
    known = subprocess.run(
        ["dpkg", "-S", *paths, *(path.removeprefix("/usr") for path in paths)], capture_output=True, text=True
    ).stdout
    packages = {line.split(":")[0] for line in known.splitlines()}
    if Path("/usr/share/zoneinfo/US").exists():  # old names of time zones, which the database knows here
        packages.add("tzdata-legacy")
    return sorted(packages)


def judge():
    """What `docker run` needs to start the same judge again, read from the one that runs here."""
    box = json.loads(run("docker", "inspect", JUDGE))[0]
    image = json.loads(run("docker", "image", "inspect", box["Image"]))[0]
    host = box["HostConfig"]
    network = json.loads(run("docker", "network", "inspect", host["NetworkMode"]))[0]
    range_ = network["IPAM"]["Config"][0]
    log = host["LogConfig"]
    options = ["--name", JUDGE, "--network", network["Name"], "--restart", host["RestartPolicy"]["Name"]]
    options += ["--log-driver", log["Type"]]
    for name, value in sorted(log["Config"].items()):
        options += ["--log-opt", f"{name}={value}"]
    for flag, values in (
        ("--cap-add", host["CapAdd"]),
        ("--cap-drop", host["CapDrop"]),
        ("--security-opt", host["SecurityOpt"]),
        ("--volume", host["Binds"]),
        ("--env", [value for value in box["Config"]["Env"] if value not in image["Config"]["Env"]]),
    ):
        for value in values or []:
            options += [flag, value]
    if host["PidsLimit"]:
        options += ["--pids-limit", str(host["PidsLimit"])]

    # as `docker images` shows it: what it takes on disk once it is unpacked
    size = run("docker", "images", "--format", "{{.Size}}", box["Config"]["Image"]).split()[0]
    number, unit = re.fullmatch(r"([\d.]+)(\w+)", size).groups()
    copied = {"Binds", "CapAdd", "CapDrop", "LogConfig", "Memory", "MemorySwap", "NetworkMode", "PidsLimit"}
    copied |= {"RestartPolicy", "SecurityOpt"}
    default = {"CgroupnsMode", "ConsoleSize", "IpcMode", "MaskedPaths", "ReadonlyPaths", "Runtime", "ShmSize"}
    unknown = sorted(name for name, value in host.items() if value and name not in copied | default)
    return {
        "image": box["Config"]["Image"],
        "id": box["Image"],
        "digest": (image.get("RepoDigests") or [""])[0],
        "megabytes": int(float(number) * {"GB": 1000, "MB": 1}[unit]),
        "memory": host["Memory"],
        "network": network["Name"],
        "network_options": [
            *(["--internal"] if network["Internal"] else []),
            *("--subnet", range_["Subnet"], "--gateway", range_["Gateway"]),
        ],
        "subnet": range_["Subnet"],
        "gateway": range_["Gateway"],
        "options": options,
        "command": box["Config"]["Cmd"] or [],
        "unknown": unknown,
    }


class Session:
    """One copy: its keys, the parts it sends and what the new machine has told so far."""

    def __init__(self, close_site):
        self.id = random_text(20)
        self.key = random_text(40)
        self.auth = digest("auth", self.key)
        self.proof = digest("check", self.key)
        self.close_site = close_site
        self.site_closed = False  # by this program, which then has to open it again if the move fails
        self.dump = None
        self.freezing = threading.Lock()
        self.machine = None
        self.address = ""
        self.lock = threading.Lock()
        self.events = queue.Queue()
        self.active = time.time()
        self.sending = 0
        self.copied_from = {}
        self.numbers = ""

        site = SITE.read_text()
        self.domain = server.domain()
        self.certificate = re.search(r"/etc/letsencrypt/live/([^/]+)/", site)[1]
        self.snippets = re.findall(r"^\s*include\s+(snippets/[^\s;*]+);", site, re.M)
        if not re.search(r"^\s*include\s+/etc/nginx/fmath-clone\*\.conf;", site, re.M):
            raise Failure(f"{SITE} thiếu dòng: include /etc/nginx/fmath-clone*.conf;")
        self.db, self.db_user, self.mail_host, self.mail_port = server.database()
        self.judge = judge()

    # ---- what the new machine gets

    def prepare(self, own_address):
        """Write the files that only exist for this copy, and measure the rest."""
        self.own_address = own_address
        (RUN / "key").write_text(self.key)
        (RUN / "gnupg").mkdir(mode=0o700)
        extra = RUN / "extra"
        extra.mkdir()
        self.count_query = count_query(self.db)
        (extra / "count.sql").write_text(self.count_query)
        (extra / "grants.sql").write_text(grants(self.db_user))
        (extra / "create.sql").write_text(server.empty_database(self.db))
        languages = (
            "select count(distinct r.language_id) from {0}.judge_judge_runtimes r"
            " join {0}.judge_judge j on j.id = r.judge_id where j.online"
        )
        values = {
            "CERTIFICATE": self.certificate,
            "MAIL_HOST": self.mail_host,
            "MAIL_PORT": self.mail_port,
            "JUDGE": JUDGE,
            "JUDGE_ID": self.judge["id"],
            "JUDGE_DIGEST": self.judge["digest"],
            "JUDGE_MEMORY": self.judge["memory"],
            "JUDGE_NETWORK": self.judge["network"],
            "JUDGE_GATEWAY": self.judge["gateway"],
            "JUDGE_LANGUAGES": sql(languages.format(self.db)).strip(),
        }
        lines = [f"{name}={shlex.quote(str(value))}" for name, value in values.items()]
        for name in ("options", "command", "network_options"):
            lines.append(f"JUDGE_{name.upper()}=({shlex.join(self.judge[name])})")
        (extra / "info.sh").write_text("\n".join(lines) + "\n")

        self.sizes = {
            "CODE": megabytes(APP, ".git", ".venv"),
            "VENV": megabytes(APP / ".venv"),
            "GIT": megabytes(APP / ".git"),
            "WWW": megabytes(WWW, COPIES.name),
            "JUDGE": self.judge["megabytes"],
        }
        self.libraries = libraries()
        self.counts = server.counts(self.db)

    def disk_needed(self):
        """Gigabytes for all parts, the Ubuntu packages (2) and some room to work in."""
        return (sum(self.sizes.values()) + 2000) // 1000 + 3

    def installer(self):
        values = {
            "DOMAIN": self.domain,
            "SESSION": self.id,
            "OLD_IP": self.own_address,
            "RELEASE": release(),
            "TIMEZONE": os.path.realpath("/etc/localtime").partition("/zoneinfo/")[2],
            "APP": APP,
            "WWW": WWW,
            "OWNER": OWNER,
            "LIBRARIES": " ".join(self.libraries),
            "DB_NAME": self.db,
            "OLD_SUBMISSIONS": self.counts[2],
            "JUDGE_IMAGE": self.judge["image"],
            "JUDGE_SUBNET": self.judge["subnet"],
            "SITE_CLOSES": "1" if self.close_site or server.is_closed() else "",
            **{f"SIZE_{name}": size for name, size in self.sizes.items()},
        }
        header = "".join(f"{name}={shlex.quote(str(value))}\n" for name, value in values.items())
        return "#!/bin/bash\n" + header + INSTALLER.read_text()

    def producer(self, part):
        """The command that writes one part to its standard output."""
        tar = ["tar", "--create", "--file=-", "--warning=no-file-changed", "--warning=no-file-removed", "--anchored"]
        code = ["--exclude=./.git", "--exclude=./.venv", "-C", APP, "."]
        www = [f"--exclude=./{COPIES.name}/*", "-C", WWW, "."]  # the empty folder goes along, with its rights
        if part in ("code", "www"):
            self.copied_from.setdefault(part, int(time.time()) - 5)
        if part == "config":
            root = Path("/")
            found = [SITE, *(Path("/etc/nginx") / name for name in self.snippets)]
            found += sorted(root.glob("etc/systemd/system/fmath-*.service"))
            found += sorted(root.glob("etc/systemd/system/fmath-*.timer"))
            found += sorted(root.glob("etc/systemd/system/fmath-*.service.d"))
            found += [Path("/etc/fmath"), Path("/etc/letsencrypt/accounts")]
            found += [Path("/etc/letsencrypt") / kind / self.certificate for kind in ("live", "archive")]
            found += [Path(f"/etc/letsencrypt/renewal/{self.certificate}.conf")]
            found += sorted(APP.parent.glob("fmath-*.tar.gz"))
            return [*tar, "-C", root, *(p.relative_to(root) for p in found), "-C", RUN / "extra", "."]
        return {
            "code": [*tar, *code],
            "venv": [*tar, "-C", APP, ".venv"],
            "git": [*tar, "-C", APP, ".git"],
            "www": [*tar, *www],
            # what changed between the copy of the files and the one of the database
            "code-changes": [*tar, f"--newer=@{self.copied_from.get('code', 0)}", "-C", APP, "."],
            "www-changes": [*tar, f"--newer=@{self.copied_from.get('www', 0)}", *www],
            "database": ["zcat", self.dump],
            "judge": ["docker", "save", self.judge["image"]],
        }.get(part)

    def freeze(self):
        """Close the site and dump the database as it is now. The dump stays on this machine as well.

        If the site stays open, or was open in between, the next call has to make a new dump.
        """
        with self.freezing:
            still_right = self.dump and server.is_closed()
            if self.close_site and not server.is_closed():
                self.site_closed = True
                server.close_site(self.db, report)
            if not still_right:
                before, self.dump = self.dump, server.dump_database(self.db)
                self.numbers = sql(self.count_query)
                report(f"Đã dump database: {self.dump} ({server.size(self.dump)})")
                if before:
                    before.unlink(missing_ok=True)

    def stream(self, part, command):
        """Yield one part, packed and encrypted. Raises Failure if it did not come out whole."""
        if part == "database":
            self.freeze()
            command = self.producer(part)
        pack = ["zstd", "-T0", "-3", "-q", "-c"]
        encrypt = ["gpg", "--homedir", RUN / "gnupg", "--batch", "--quiet", "--no-symkey-cache"]
        encrypt += ["--pinentry-mode", "loopback", "--passphrase-file", RUN / "key"]
        encrypt += ["--cipher-algo", "AES256", "--compress-algo", "none", "--symmetric"]
        processes = []
        with tempfile.TemporaryFile() as errors:
            try:
                source = subprocess.DEVNULL
                for words in (command, pack, encrypt):
                    words = ["nice", "-n", "10", *(str(word) for word in words)]
                    process = subprocess.Popen(words, stdin=source, stdout=subprocess.PIPE, stderr=errors)
                    if processes:
                        processes[-1].stdout.close()
                    processes.append(process)
                    source = process.stdout
                while chunk := source.read(1 << 18):
                    yield chunk
                codes = [process.wait() for process in processes]
                if command[0] == "tar" and codes[0] == 1:
                    codes[0] = 0  # a file, such as a log, changed while tar read it
                if any(codes):
                    errors.seek(0)
                    raise Failure(errors.read()[-300:].decode(errors="replace").strip() or f"mã lỗi {codes}")
            finally:
                for process in processes:
                    if process.poll() is None:
                        process.kill()
                        process.wait()

    def check(self):
        """Is the new machine open to the internet? Ask it for a file that only it has."""
        lines = []
        for scheme, port in (("http", 80), ("https", 443)):
            url = f"{scheme}://{self.domain}/.well-known/acme-challenge/fmath-clone"
            command = ["curl", "-fsS", "-m", "10", "--resolve", f"{self.domain}:{port}:{self.address}", url]
            got = subprocess.run(command, capture_output=True, text=True).stdout.strip()
            lines.append(f"{port} {'ok' if hmac.compare_digest(got.encode(), self.proof.encode()) else 'no'}\n")
        return "".join(lines)

    # ---- the address, open only as long as this program runs

    def open(self):
        NGINX.write_text(
            f"location ^~ /clone/{self.id} {{\n"
            f"    proxy_pass http://unix:{RUN}/sock;\n"
            "    proxy_http_version 1.1;\n"
            "    proxy_set_header Host $host;\n"
            "    proxy_set_header X-Real-IP $remote_addr;\n"
            "    proxy_buffering off;\n"
            "    proxy_read_timeout 15m;\n"
            "    proxy_send_timeout 15m;\n"
            "    client_max_body_size 16k;\n"
            "    access_log off;\n"
            "}\n"
        )
        run("nginx", "-t")
        run("systemctl", "reload", "nginx")

    def close(self):
        NGINX.unlink(missing_ok=True)
        run("systemctl", "reload", "nginx")

    def reopen(self):
        """Undo the closing of the site: the new machine did not take over after all."""
        server.open_site()
        self.site_closed = False
        report("Đã mở lại site ở máy này")

    def command(self):
        """The one line for the new machine, by the first way in that works from outside."""
        url = f"https://{self.domain}/clone/{self.id}"
        ways = [[]]
        if self.own_address:
            ways.append(["--resolve", f"{self.domain}:443:{self.own_address}"])
        for _ in range(4):  # nginx needs a moment to take over the new address
            for way in ways:
                ping = subprocess.run(["curl", "-fsS", "-m", "8", *way, f"{url}/ping"], capture_output=True)
                if ping.stdout == b"ok\n":
                    return shlex.join(["curl", "-fsSL", *way, url]) + f" | sudo bash -s -- {self.key}"
            time.sleep(1)
        raise Failure(f"không mở được https://{self.domain} từ bên ngoài, nên máy mới sẽ không tải được gì.")


def report(text):
    say(f"{time.strftime('%H:%M')}  {text}")


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    timeout = 900

    def version_string(self):
        return "fmath-clone"

    def log_message(self, *args):
        pass

    def answer(self, text, status=200):
        body = text.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        """The key in the command, and the first machine that came with it."""
        session = self.server.session
        given = self.headers.get("Authorization", "").encode()
        machine = self.headers.get("X-Machine", "").encode()
        if not machine or not hmac.compare_digest(given, f"Bearer {session.auth}".encode()):
            return False
        with session.lock:
            if session.machine is None:
                session.machine = machine
        session.active = time.time()
        return hmac.compare_digest(machine, session.machine)

    def do_GET(self):
        session = self.server.session
        path = self.path.removeprefix(f"/clone/{session.id}")
        if path == "":
            return self.answer(session.installer())
        if path == "/ping":
            return self.answer("ok\n")
        if not self.allowed():
            return self.answer("no\n", 403)
        if path == "/numbers":
            return self.answer(session.numbers)
        if path == "/check":
            return self.answer(session.check())
        command = session.producer(path.removeprefix("/part/")) if path.startswith("/part/") else None
        if command is None:
            return self.answer("?\n", 404)
        self.send_part(path.removeprefix("/part/"), command)

    def do_POST(self):
        session = self.server.session
        path = self.path.removeprefix(f"/clone/{session.id}")
        size = min(int(self.headers.get("Content-Length") or 0), 4096)
        text = self.rfile.read(size).decode(errors="replace")
        text = "".join(letter for letter in text if letter.isprintable())[:300]
        if not self.allowed():
            return self.answer("no\n", 403)
        if path == "/hello":
            session.address = self.headers.get("X-Real-IP", "")
            self.answer(f"{session.address}\n")
            session.events.put(("hello", text))
        elif path == "/alive":  # allowed() has noted the time
            self.answer("ok\n")
        elif path in ("/step", "/fail", "/done"):
            self.answer("ok\n")
            session.events.put((path[1:], text))
        else:
            self.answer("?\n", 404)

    def send_part(self, part, command):
        session = self.server.session
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Transfer-Encoding", "chunked")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        # Without the empty chunk at the end the other side sees a broken transfer, so a part that
        # failed here can never pass for a whole one there.
        self.close_connection = True
        with session.lock:
            session.sending += 1
        try:
            for chunk in session.stream(part, command):
                self.wfile.write(b"%x\r\n%s\r\n" % (len(chunk), chunk))
            self.wfile.write(b"0\r\n\r\n")
        except Failure as failure:
            session.events.put(("error", f"Không gửi được phần {part}: {failure}"))
        except OSError:
            session.events.put(("error", f"Máy mới ngắt kết nối khi đang nhận phần {part}"))
        finally:
            with session.lock:
                session.sending -= 1
            session.active = time.time()


class Server(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True


def follow(session, hours):
    """Show what the new machine reports until it is done. False when time runs out."""
    deadline = time.time() + hours * 3600
    while True:
        try:
            kind, text = session.events.get(timeout=1)
        except queue.Empty:
            now = time.time()
            silence = SILENCE_WHILE_CLOSED if session.site_closed else SILENCE
            if session.machine is None and now > deadline:
                return False
            if session.machine and not session.sending and now - session.active > silence:
                return False
            continue
        if kind == "hello":
            text = f"Máy mới đã kết nối: {session.address} ({text})"
        elif kind == "fail":
            text = f"Máy mới dừng lại: {text}"
        elif kind == "error":  # the new machine tries again by itself
            text = f"Lỗi: {text}"
        report(text)
        if kind == "step" and session.close_site:  # it has begun to copy
            session.freeze()
        if kind == "fail" and session.site_closed:
            session.reopen()
        if kind == "done":
            return True


def attempt(action):
    """Do one part of the cleaning up, so that its failure does not keep the others from happening."""
    try:
        action()
    except (Failure, OSError) as failure:
        say(f"Lưu ý: {failure}")


def clear():
    """Remove everything that belongs to one copy, the key first of all."""
    subprocess.run(["gpgconf", "--homedir", RUN / "gnupg", "--kill", "all"], capture_output=True)
    for path in sorted(RUN.iterdir(), key=lambda path: path.name != "key"):
        if path.name != "lock":
            shutil.rmtree(path) if path.is_dir() else path.unlink()


def public_address():
    with contextlib.suppress(Failure):
        return run("curl", "-4", "-fsS", "-m", "8", "https://checkip.amazonaws.com").strip()
    return ""


def cancel(*_):
    raise KeyboardInterrupt


def copy(options):
    # Set here because a program that was started in the background ignores SIGINT.
    signal.signal(signal.SIGINT, cancel)
    signal.signal(signal.SIGTERM, cancel)
    say("Đang kiểm kê dữ liệu…")
    session = Session(not options.khong_dong_site)
    done = False
    listener = None
    try:
        session.prepare(options.ip or public_address())
        listener = Server(str(RUN / "sock"), Handler)
        listener.session = session
        shutil.chown(RUN / "sock", "root", "www-data")
        os.chmod(RUN / "sock", 0o660)
        threading.Thread(target=listener.serve_forever, daemon=True).start()

        def hang_up(*_):
            if session.machine is None:
                cancel()

        signal.signal(signal.SIGHUP, hang_up)
        session.open()
        command = session.command()
        until = time.strftime("%H:%M", time.localtime(time.time() + options.gio * 3600))
        say(f"""
Sẽ chép: code, đề, bộ test, ảnh, database ({server.in_words(session.counts)}), \
chứng chỉ HTTPS và máy chấm.
Máy mới cần: Ubuntu {release()} (Intel/AMD 64-bit), \
RAM từ 2 GB (nên có 4 GB), ổ cứng trống {session.disk_needed()} GB.

Dán lệnh này vào máy mới:

{command}

Lệnh hết hạn lúc {until} và chỉ dùng được trên một máy.
Đừng gửi lệnh cho ai: người có nó lấy được toàn bộ dữ liệu và mật khẩu của site.
Để cửa sổ này mở cho tới khi chép xong. Nhấn Ctrl+C để hủy.
""")
        if session.judge["unknown"]:
            say(f"Lưu ý: máy chấm có tùy chọn Docker chưa được chép: {', '.join(session.judge['unknown'])}.\n")
        for contest in server.contests_now(session.db):
            say(f"Lưu ý: cuộc thi {contest} đang diễn ra.\n")
        if server.is_closed():
            say("Site ở máy này đang đóng sẵn, và vẫn đóng kể cả khi chép hỏng hoặc bị hủy.\n")
        elif session.close_site:
            say("""Khi máy mới bắt đầu chép, site ở máy này tự đóng và khách thấy trang "FMath đang bảo trì".
Chép hỏng hoặc bị hủy thì site tự mở lại.
""")
        else:
            say("Chép thử: site ở máy này vẫn mở, những gì khách làm sau lúc dump database sẽ không có ở máy mới.\n")
        done = follow(session, options.gio)
        if not done:
            say("\nHết thời gian chờ, lệnh đã bị hủy. Chạy lại sudo fmath-clone để lấy lệnh mới.")
        elif server.is_closed():
            say(f"\nĐổi DNS của {session.domain} sang {session.address} ngay.")
            say('Cho tới lúc đó khách vẫn thấy trang "FMath đang bảo trì" ở máy này.')
            say("Muốn quay về dùng máy này: sudo fmath-bao-tri tat")
        else:
            say(f"\nKhách vẫn đang vào máy này cho tới khi bạn đổi DNS của {session.domain} sang {session.address}.")
    except KeyboardInterrupt:
        say("\nĐã hủy, lệnh vừa in không còn dùng được.")
    finally:
        for number in (signal.SIGHUP, signal.SIGINT, signal.SIGTERM):
            signal.signal(number, signal.SIG_IGN)
        if session.site_closed and not done:
            attempt(session.reopen)
        elif server.is_closed() and not done:
            say("Site ở máy này vẫn đóng. Mở lại: sudo fmath-bao-tri tat")
        attempt(session.close)
        if listener:
            listener.shutdown()
        attempt(clear)
    return 0 if done else 1


def main():
    parser = argparse.ArgumentParser(
        prog="fmath-clone",
        description="In ra một lệnh để chuyển toàn bộ FMath sang máy chủ khác. Trong lúc chuyển, site ở máy này đóng"
        ' và khách thấy trang "FMath đang bảo trì".',
        add_help=False,
    )
    parser.add_argument("-h", "--help", action="help", help="xem hướng dẫn này")
    parser.add_argument(
        "--khong-dong-site",
        action="store_true",
        help="chép thử, site ở máy này vẫn mở: những gì khách làm sau lúc dump database sẽ không có ở máy mới",
    )
    parser.add_argument("--dong-site", action="store_true", help=argparse.SUPPRESS)  # what it does anyway by now
    parser.add_argument("--gio", type=float, default=2, metavar="SỐ", help="số giờ lệnh còn hiệu lực (mặc định 2)")
    parser.add_argument("--ip", metavar="ĐỊA_CHỈ", help="địa chỉ của máy này, khi hai máy chung một mạng riêng")
    options = parser.parse_args()

    def work():
        with server.alone():
            shutil.chown(RUN, "root", "www-data")
            os.chmod(RUN, 0o750)
            clear()  # what is left if the last run was killed
            return copy(options)

    server.start("fmath-clone", work)


if __name__ == "__main__":
    main()
