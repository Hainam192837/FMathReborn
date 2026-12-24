#!/bin/bash
# Turns this machine into a copy of an FMath server.
#
# fmath_clone.py on the old server sends this script with its own values (DOMAIN, SESSION, …) in
# front, and prints the command that runs it. Running it again is safe: it carries on or starts
# over, and a site that already worked here is put aside, never thrown away.

set -uo pipefail

STATE=/var/lib/fmath-clone
LOG=/var/log/fmath-clone.log
UNITS=(fmath-web fmath-ws fmath-celery fmath-bridge)
URL=https://$DOMAIN/clone/$SESSION
CHALLENGES=$WWW/acme/.well-known/acme-challenge
VIA=()       # curl options that go to the old server directly instead of through a proxy
CONNECTED=
RUNNING=     # process groups to end when this script ends
PULLING=
NOTES=()

say() { # on the screen, and in the log for when that window was closed
  printf '%s\n' "$*"
  [ ! -w "$LOG" ] || printf '%s\n' "$*" >>"$LOG"
}

digest() { printf '%s:%s' "$1" "$KEY" | sha256sum | cut -d ' ' -f 1; }

stop() { # why
  say
  say "$*"
  tell fail "$*"
  exit 1
}

tidy() {
  [ -z "$RUNNING" ] || kill -- "-$RUNNING" 2>/dev/null
  [ -z "$PULLING" ] || kill -- "-$PULLING" 2>/dev/null
  gpgconf --homedir "$STATE/gnupg" --kill all 2>/dev/null
  rm -rf "${STATE:?}"/{config,gnupg,key,header,reply,database.sql,rows.old,rows.new,pull,pull.log}
  rm -f "$CHALLENGES/fmath-clone"
}

# ---- talking to the old server

ask() { # path, more options for curl
  local path=$1
  shift
  curl -4 -fsS --connect-timeout 15 --speed-limit 1 --speed-time 300 "${VIA[@]}" -H "@$STATE/header" "$@" "$URL/$path"
}

tell() { # step, alive, fail or done, and a line of text for the person who watches the old server
  local try
  [ -n "$CONNECTED" ] || return 0
  for try in 1 2 3; do
    if ask "$1" -m 10 --data-binary "$2" >/dev/null 2>&1; then break; fi
    case $1 in step | alive) break ;; esac # another one follows; the last word has to arrive
    sleep 2
  done
}

decrypt() {
  gpg --homedir "$STATE/gnupg" --batch --quiet --no-symkey-cache --pinentry-mode loopback \
    --passphrase-file "$STATE/key" --decrypt | zstd -dcq
}

unpack() { # part, directory, more options for tar
  local part=$1 directory=$2 try
  shift 2
  mkdir -p "$directory"
  for try in 1 2 3; do
    if ask "part/$part" | decrypt | tar -x -C "$directory" "$@"; then return 0; fi
    echo "Lần $try nhận phần $part không trọn vẹn"
    sleep $((try * 5))
  done
  return 1
}

# ---- steps

# Runs a function and leaves its result in RESULT; the output goes to the log. The function stops at
# its first error, but only as long as neither step nor its callers are part of an `if`, `&&` or
# `||`: bash ignores `set -e` in everything below those.
step() { # title, function and its arguments
  local title=$1 start=$SECONDS told=$SECONDS before output
  shift
  tell step "$title"
  before=$(wc -l <"$LOG")
  printf '\n=== %s  %s\n' "$(date +%T)" "$title" >>"$LOG"
  set -m # a process group of its own, so that everything in it can be ended together
  (set -Eeuo pipefail; "$@") >>"$LOG" 2>&1 </dev/null 9>&- &
  RUNNING=$!
  set +m
  while kill -0 "$RUNNING" 2>/dev/null; do
    [ ! -t 1 ] || printf '\r\033[K  %s… %s giây' "$title" "$((SECONDS - start))"
    sleep 1
    if [ "$((SECONDS - told))" -ge 60 ]; then # or the old server would think that this one is gone
      tell alive "$title"
      told=$SECONDS
    fi
  done
  wait "$RUNNING"
  RESULT=$?
  RUNNING=
  [ ! -t 1 ] || printf '\r\033[K'
  if [ "$RESULT" = 0 ]; then
    say "  $title: xong, $((SECONDS - start)) giây"
  else
    output=$(tail -n "+$((before + 3))" "$LOG" | tail -n 15 | sed 's/^/    /')
    say "  $title: LỖI"
    printf '%s\n' "$output"
  fi
}

must() { # like step, but without it there is no point in going on
  step "$@"
  [ "$RESULT" = 0 ] || stop "Dừng ở bước \"$1\". Chi tiết nằm trong $LOG. Sửa xong thì dán lại đúng lệnh vừa rồi để làm tiếp."
}

copy_part() { # title, part, directory
  if [ -e "$STATE/have/$SESSION.$2" ]; then
    say "  $1: đã có từ lần trước"
    return
  fi
  must "$1" unpack "$2" "$3"
  touch "$STATE/have/$SESSION.$2"
}

listener() { # port: the program that has it open
  ss -ltnpH "sport = :$1" 2>/dev/null | grep -oP 'users:\(\("\K[^"]+' | head -1
}

free_gb() { df -Pk "$1" | awk 'NR == 2 { printf "%d", $4 / 1000000 }'; }

# Did an earlier run of this same command get as far as replacing the site? Then what is in its place
# is only half a copy. After any other copy it may be a site that is in use.
half_done() { [ "$(cat "$STATE/unfinished" 2>/dev/null)" = "$SESSION" ]; }

submissions_here() {
  command -v mysql >/dev/null && mysql -NB -e "select count(*) from \`$DB_NAME\`.judge_submission" 2>/dev/null
}

preflight() {
  local name memory needed code port program here answer
  ! grep -qs "/clone/$SESSION " /etc/nginx/fmath-clone.conf ||
    stop "Đây chính là máy cũ. Dán lệnh này vào máy mới."
  name=$(. /etc/os-release && echo "$NAME $VERSION_ID")
  [ "$name" = "Ubuntu $RELEASE" ] || stop "Máy mới phải là Ubuntu $RELEASE như máy cũ. Máy này là $name."
  [ "$(uname -m)" = x86_64 ] || stop "Máy mới phải dùng CPU Intel/AMD 64-bit. Máy này là $(uname -m)."
  [ -d /run/systemd/system ] || stop "Máy này không chạy systemd nên không cài được."
  if id "$OWNER" >/dev/null 2>&1 && [ "$(getent passwd "$OWNER" | cut -d: -f6)" != "${APP%/*}" ]; then
    stop "Máy này đã có user $OWNER nhưng thư mục nhà không phải ${APP%/*}."
  fi

  memory=$(awk '/MemTotal/ { printf "%d", $2 / 1000 }' /proc/meminfo)
  [ "$memory" -ge 1800 ] || stop "Máy này chỉ có $memory MB RAM. Cần từ 2 GB, nên có 4 GB."
  needed=$((SIZE_CODE + SIZE_VENV + SIZE_GIT + SIZE_WWW + 2000))
  docker image inspect "$JUDGE_IMAGE" >/dev/null 2>&1 || needed=$((needed + SIZE_JUDGE))
  needed=$((needed / 1000 + 3))
  [ "$(free_gb /var/lib)" -ge "$needed" ] || stop "Ổ cứng chỉ còn trống $(free_gb /var/lib) GB, cần $needed GB."

  for port in 80 443 3306 6379 8001 9998 9999; do
    program=$(listener "$port")
    case "$port:$program" in
      *: | 80:nginx | 443:nginx | 3306:mariadbd | 6379:redis-server) ;;
      # one active service is enough: while a site is closed for maintenance only its bridge runs
      *) systemctl is-active --quiet "${UNITS[@]}" || stop "Cổng $port đang được $program dùng. Hãy dùng một máy trống." ;;
    esac
  done
  if [ -n "$(ip -4 route show | grep -v 'dev br-' | grep "^${JUDGE_SUBNET%.*.*}\.")" ]; then
    stop "Mạng của máy này trùng dải $JUDGE_SUBNET mà máy chấm dùng."
  fi

  mkdir -p "$STATE"/{have,gnupg}
  chmod 700 "$STATE" "$STATE/gnupg"
  [ -s "$STATE/machine" ] || cat /proc/sys/kernel/random/uuid >"$STATE/machine"
  printf '%s' "$KEY" >"$STATE/key"
  printf 'Authorization: Bearer %s\nX-Machine: %s\n' "$(digest auth)" "$(cat "$STATE/machine")" >"$STATE/header"

  if [ -n "$OLD_IP" ]; then
    VIA=(--resolve "$DOMAIN:443:$OLD_IP")
    [ "$(ask ping -m 10 2>/dev/null)" = ok ] || VIA=()
  fi
  code=$(ask hello -m 30 -o "$STATE/reply" -w '%{http_code}' --data-binary "$(hostname)" 2>/dev/null)
  case $code in
    200) NEW_IP=$(cat "$STATE/reply") CONNECTED=1 ;;
    403) stop "Máy cũ không nhận lệnh này: chép thiếu ký tự, hoặc lệnh đã dùng ở máy khác. Chạy lại sudo fmath-clone trên máy cũ để lấy lệnh mới." ;;
    *) stop "Máy cũ không còn chờ lệnh này. Chạy lại sudo fmath-clone trên máy cũ để lấy lệnh mới." ;;
  esac

  here=$(submissions_here)
  if ! half_done && [ -z "$FORCE" ] && { [ -n "$here" ] || [ -e "$APP" ]; }; then
    say
    say "Máy này đã có FMath với ${here:-0} bài nộp (máy cũ có $OLD_SUBMISSIONS)."
    [ "${here:-0}" -le "$OLD_SUBMISSIONS" ] ||
      say "Máy này nhiều bài nộp hơn máy cũ: có thể đây mới là site đang chạy thật!"
    say "Chép tiếp sẽ thay toàn bộ bằng dữ liệu của máy cũ. Bản đang có được giữ lại trong ${APP%/*}."
    { exec 3<>/dev/tty; } 2>/dev/null || stop "Muốn thay thì thêm --ghi-de vào cuối lệnh."
    printf 'Gõ "thay" để tiếp tục: ' >&3
    read -r answer <&3
    exec 3>&-
    [ "$answer" = thay ] || stop "Đã dừng. Site trên máy này không bị thay đổi."
  fi
}

install_packages() {
  export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=l
  local apt=(apt-get -y -o DPkg::Lock::Timeout=600) docker=docker.io zone
  if command -v dockerd; then docker=; fi
  dpkg --configure -a || true
  "${apt[@]}" update || echo "apt update báo lỗi, vẫn thử cài"
  # shellcheck disable=SC2086 # lists of package names
  "${apt[@]}" install --no-remove mariadb-server redis-server nginx certbot gettext git python3 openssl \
    zstd gpg gpg-agent tzdata $docker $LIBRARIES
  zone=/usr/share/zoneinfo/$TIMEZONE
  if [ -e "$zone" ] && [ "$(readlink -f /etc/localtime)" != "$(readlink -f "$zone")" ]; then
    ln -sfn "$zone" /etc/localtime
    echo "$TIMEZONE" >/etc/timezone
    systemctl restart mariadb # it reads the time zone only when it starts
  fi
  systemctl enable --now mariadb redis-server nginx docker certbot.timer
  id "$OWNER" 2>/dev/null || useradd --create-home --shell /bin/bash "$OWNER"
}

get_config() {
  rm -rf "${STATE:?}/config"
  # by number: the judge in its container reads its key as group 1000, whatever that is called here
  unpack config "$STATE/config" --numeric-owner
}

pull_judge() {
  [ "$(docker image inspect --format '{{.Id}}' "$JUDGE_IMAGE" 2>/dev/null)" != "$JUDGE_ID" ] || return 0
  [ -n "$JUDGE_DIGEST" ] && docker pull --quiet "$JUDGE_DIGEST" && docker tag "$JUDGE_DIGEST" "$JUDGE_IMAGE"
}

wait_for_judge() {
  local try
  for try in $(seq 2400); do
    [ ! -e "$STATE/pull" ] || break
    sleep 1
  done
  cat "$STATE/pull.log"
  if [ "$(cat "$STATE/pull" 2>/dev/null)" = 0 ]; then return 0; fi
  echo "Không tải được từ Docker Hub, lấy từ máy cũ"
  for try in 1 2 3; do
    if ask part/judge | decrypt | docker load; then return 0; fi
    sleep $((try * 5))
  done
  return 1
}

get_database() {
  local try
  for try in 1 2 3; do
    if ask part/database | decrypt >"$STATE/database.sql"; then break; fi
    [ "$try" != 3 ] || return 1
    sleep $((try * 5))
  done
  tail -c 300 "$STATE/database.sql" | grep '^-- Dump completed'
  ask numbers >"$STATE/rows.old"
  # files that came or changed on the old server since they were copied
  unpack code-changes "$APP.moi"
  unpack www-changes "$WWW.moi"
}

put_in_place() {
  local now from=$STATE/config path
  now=$(date +%Y%m%d-%H%M%S)
  systemctl stop "${UNITS[@]}" 2>/dev/null || true
  if ! half_done; then # what is here now may be somebody's site: keep it
    if [ -n "$(submissions_here)" ]; then
      (umask 077 && mysqldump --single-transaction "$DB_NAME" | gzip >"${APP%/*}/fmath-truoc-khi-chep-$now.sql.gz")
    fi
    [ ! -e "$APP" ] || mv "$APP" "$APP.truoc-$now"
    [ ! -e "$WWW" ] || mv "$WWW" "$WWW.truoc-$now"
    echo "$SESSION" >"$STATE/unfinished"
  fi
  rm -rf "${STATE:?}/have" "${APP:?}" "${WWW:?}" # only what this command left half done
  mv "$APP.moi" "$APP"
  mv "$WWW.moi" "$WWW"
  if [ -n "$NEW_IP" ] && [ -n "$OLD_IP" ]; then
    sed -i "s/\b${OLD_IP//./\\.}\b/$NEW_IP/g" "$APP/tmath/secret_settings.py"
  fi
  for path in "$from${APP%/*}"/fmath-*.tar.gz; do # backups kept next to the site
    [ ! -e "$path" ] || install -m 600 -o "$OWNER" -g "$OWNER" "$path" "${APP%/*}/"
  done
  for path in fmath-clone fmath-dump fmath-bao-tri; do
    ln -sfn "$APP/deploy/clone/${path//-/_}.py" "/usr/local/bin/$path"
  done

  cp -a "$from/etc/nginx/sites-available/fmath" /etc/nginx/sites-available/
  cp -a "$from/etc/nginx/snippets/"* /etc/nginx/snippets/
  ln -sfn /etc/nginx/sites-available/fmath /etc/nginx/sites-enabled/fmath
  cp -a "$from/etc/systemd/system/"fmath-* /etc/systemd/system/
  cp -a "$from/etc/fmath" /etc/
  if [ "$(expires "$from/etc/letsencrypt")" -gt "$(expires /etc/letsencrypt)" ]; then
    install -d -m 700 /etc/letsencrypt/{live,archive,accounts}
    install -d /etc/letsencrypt/renewal
    for path in live archive; do
      rm -rf "/etc/letsencrypt/$path/${CERTIFICATE:?}"
      cp -a "$from/etc/letsencrypt/$path/$CERTIFICATE" "/etc/letsencrypt/$path/"
    done
    cp -a "$from/etc/letsencrypt/renewal/$CERTIFICATE.conf" /etc/letsencrypt/renewal/
    cp -a "$from/etc/letsencrypt/accounts/." /etc/letsencrypt/accounts/
  fi

  mysql <"$from/grants.sql"
  mysql <"$from/create.sql"
  mysql "$DB_NAME" <"$STATE/database.sql"
  mysql -NB <"$from/count.sql" >"$STATE/rows.new"
  mysql -e "update \`$DB_NAME\`.judge_judge set online = 0"
  if [ "$(mysql -NB -e 'select count(*) from mysql.time_zone_name')" = 0 ]; then
    mysql_tzinfo_to_sql /usr/share/zoneinfo 2>/dev/null | mysql mysql
  fi
}

expires() { # directory like /etc/letsencrypt: when the site's certificate ends, in seconds
  local end
  end=$(openssl x509 -noout -enddate -in "$1/live/$CERTIFICATE/cert.pem" 2>/dev/null | cut -d= -f2)
  if [ -n "$end" ]; then date -d "$end" +%s; else echo 0; fi
}

page() { # path: the status of that page on this machine, over HTTPS with the real certificate
  curl -s -o /dev/null -m 15 -w '%{http_code}' --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN$1"
}

start_site() {
  local try
  docker network inspect "$JUDGE_NETWORK" >/dev/null 2>&1 ||
    docker network create "${JUDGE_NETWORK_OPTIONS[@]}" "$JUDGE_NETWORK"
  if command -v ufw && [[ $(ufw status) == *"Status: active"* ]]; then
    ufw allow 80,443/tcp
    ufw allow proto tcp from "$JUDGE_SUBNET" to "$JUDGE_GATEWAY" port 9999
  fi
  systemctl daemon-reload
  systemctl enable "${UNITS[@]}"
  systemctl restart "${UNITS[@]}"
  if [ -e /etc/systemd/system/fmath-dump.timer ]; then systemctl enable --now fmath-dump.timer; fi
  rm -f /etc/nginx/fmath-clone-bao-tri.conf # this machine may have been closed since an earlier move
  nginx -t
  systemctl reload-or-restart nginx
  for try in $(seq 90); do
    if [ "$(page /)" = 200 ]; then return 0; fi
    sleep 1
  done
  journalctl -u fmath-web -n 25 --no-pager
  return 1
}

start_judge() {
  local total memory=$JUDGE_MEMORY try
  total=$(awk '/MemTotal/ { printf "%.0f", $2 * 1024 }' /proc/meminfo)
  if [ "$memory" -gt $((total * 6 / 10)) ]; then memory=$((total * 6 / 10)); fi
  docker rm -f "$JUDGE" 2>/dev/null || true
  docker run --detach "${JUDGE_OPTIONS[@]}" --memory "$memory" --memory-swap "$memory" \
    "$JUDGE_IMAGE" "${JUDGE_COMMAND[@]}"
  for try in $(seq 90); do
    if [ "$(mysql -NB -e "select count(*) from \`$DB_NAME\`.judge_judge where online")" -gt 0 ]; then return 0; fi
    sleep 2
  done
  docker logs --tail 20 "$JUDGE"
  return 1
}

rows() { awk -F '\t' -v table="$1" '$1 == table { print $2 }' "$STATE/rows.new"; }

finish() {
  local tables different languages style live outside path
  tables=$(wc -l <"$STATE/rows.old")
  different=$(LC_ALL=C join -t $'\t' -a1 -a2 -e 'không có' -o 0,1.2,2.2 \
    <(LC_ALL=C sort "$STATE/rows.old") <(LC_ALL=C sort "$STATE/rows.new") |
    awk -F '\t' '$2 != $3 { printf "%s%s (máy cũ %s, ở đây %s)", sep, $1, $2, $3; sep = ", " }')
  [ -z "$different" ] ||
    NOTES+=("Số dòng lệch ở bảng $different. Nếu máy cũ vẫn đang có người dùng thì đây là chuyện bình thường.")

  for path in /problems/ /admin/login/; do
    [ "$(page "$path")" = 200 ] || NOTES+=("Trang $path không mở được. Xem: sudo journalctl -u fmath-web -n 50")
  done
  style=$(curl -s -m 15 --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN/" | grep -oE '/static/[^"]+\.css[^"]*' | head -1)
  if [ -z "$style" ] || [ "$(page "$style")" != 200 ]; then NOTES+=("File giao diện không tải được, trang sẽ bị vỡ."); fi
  live=$(curl -s -o /dev/null -m 3 -w '%{http_code}' --http1.1 --resolve "$DOMAIN:443:127.0.0.1" \
    -H 'Connection: Upgrade' -H 'Upgrade: websocket' -H 'Sec-WebSocket-Version: 13' \
    -H 'Sec-WebSocket-Key: Zm1hdGgtY2xvbmUtY2hrcw==' -H "Origin: https://$DOMAIN" "https://$DOMAIN/ws/submissions/")
  [ "$live" = 101 ] || NOTES+=("Kết quả chấm không tự cập nhật trên trang. Xem: sudo journalctl -u fmath-ws -n 50")
  for path in "${UNITS[@]}" certbot.timer; do # the timer renews the certificate
    systemctl is-active --quiet "$path" || NOTES+=("Dịch vụ $path không chạy. Xem: sudo journalctl -u $path -n 50")
  done
  if [ -n "$MAIL_HOST" ] && ! timeout 10 bash -c "exec 3<>/dev/tcp/$MAIL_HOST/$MAIL_PORT" 2>/dev/null; then
    NOTES+=("Máy này không nối được tới $MAIL_HOST cổng $MAIL_PORT nên chưa gửi được mail. Nhà cung cấp có thể đang chặn cổng gửi mail.")
  fi

  mkdir -p "$CHALLENGES"
  digest check >"$CHALLENGES/fmath-clone"
  outside=$(ask check -m 40 2>/dev/null) || CONNECTED=
  rm -f "$CHALLENGES/fmath-clone"

  say
  say "Xong sau $((SECONDS / 60)) phút $((SECONDS % 60)) giây. Máy này đã chạy FMath bằng dữ liệu của máy cũ."
  say
  say "  Database       $(rows auth_user) thành viên, $(rows judge_problem) bài tập, $(rows judge_submission) bài nộp"
  if [ -z "$different" ]; then say "                 cả $tables bảng đều khớp máy cũ"; fi
  say "  Trang web      mở được, chứng chỉ HTTPS còn hạn đến $(date -d "@$(expires /etc/letsencrypt)" +%d/%m/%Y)"
  if [ -n "$JUDGE_UP" ]; then
    languages=$(mysql -NB -e "select count(distinct r.language_id) from \`$DB_NAME\`.judge_judge_runtimes r
      join \`$DB_NAME\`.judge_judge j on j.id = r.judge_id where j.online")
    say "  Máy chấm       đang chạy, nhận $languages ngôn ngữ (máy cũ: $JUDGE_LANGUAGES)"
  else
    say "  Máy chấm       CHƯA CHẠY, bài nộp sẽ nằm chờ. Xem: sudo docker logs --tail 50 $JUDGE"
    if systemd-detect-virt --quiet --container; then
      NOTES+=("Máy này là container ($(systemd-detect-virt --container)) chứ không phải máy ảo, có thể vì vậy mà máy chấm không chạy được.")
    fi
  fi
  if [ "$outside" = $'80 ok\n443 ok' ]; then
    say "  Từ internet    vào được cổng 80 và 443"
  elif [ -z "$CONNECTED" ]; then
    say "  Từ internet    chưa kiểm tra được vì máy cũ không còn trả lời. Nhớ mở cổng 80 và 443 cho máy này"
    say "                 ở trang quản lý của nhà cung cấp (Security Group, Firewall) trước khi đổi DNS."
  else
    say "  Từ internet    CHƯA VÀO ĐƯỢC. Mở cổng 80 và 443 cho máy này ở trang quản lý của nhà cung cấp"
    say "                 (Security Group, Firewall) trước khi đổi DNS."
  fi
  for path in "${NOTES[@]}"; do say "  Lưu ý          $path"; done
  for path in "$APP".truoc-* "$WWW".truoc-* "${APP%/*}"/fmath-truoc-khi-chep-*; do
    [ ! -e "$path" ] || say "  Bản trước      $path (xóa khi không cần nữa)"
  done
  say
  say "Việc còn lại: vào Cloudflare, mục DNS, sửa bản ghi A của $DOMAIN thành ${NEW_IP:-địa chỉ IP của máy này}"
  if [ -n "$SITE_CLOSES" ] && [ -n "$CONNECTED" ]; then
    say "Site ở máy cũ đã đóng, khách đang thấy trang bảo trì, nên đổi ngay."
  else
    say "Trước lúc đó khách vẫn vào máy cũ, và những gì họ làm từ bây giờ sẽ không có ở đây. Nếu để lâu mới đổi,"
    say "chạy lại sudo fmath-clone trên máy cũ rồi dán lệnh mới vào đây để lấy dữ liệu mới nhất."
  fi
}

main() {
  local word
  KEY='' FORCE='' NEW_IP='' JUDGE_UP=''
  for word in "$@"; do
    case $word in
      --ghi-de) FORCE=1 ;;
      -*) stop "Không có tùy chọn $word" ;;
      *) KEY=$word ;;
    esac
  done
  [ "$(id -u)" = 0 ] || stop "Cần quyền root. Dán nguyên dòng lệnh, có cả chữ sudo."
  [ -n "$KEY" ] || stop "Thiếu khóa ở cuối lệnh. Chép lại nguyên dòng lệnh trên máy cũ."
  umask 022
  exec 9>/run/fmath-clone-install.lock
  flock -n 9 || stop "Bộ cài đang chạy ở cửa sổ khác. Xem nó: sudo tail -f $LOG"
  trap tidy EXIT
  trap 'stop "Đã dừng giữa chừng. Dán lại đúng lệnh vừa rồi để làm tiếp."' INT TERM
  trap '' HUP # goes on when the terminal closes

  (umask 077 && touch "$LOG")
  say "Chép FMath ($DOMAIN) sang máy này. Thường mất khoảng 10 phút."
  preflight
  [ -n "$(ls "$STATE/have/$SESSION".* 2>/dev/null)" ] || rm -rf "${STATE:?}"/have/* "${APP:?}.moi" "${WWW:?}.moi"

  must "Cài phần mềm" install_packages
  must "Nhận cấu hình" get_config
  # shellcheck disable=SC1091 # comes from the old server
  . "$STATE/config/info.sh"
  rm -f "$STATE/pull"
  set -m
  (pull_judge >"$STATE/pull.log" 2>&1 </dev/null; echo $? >"$STATE/pull") 9>&- &
  PULLING=$!
  set +m
  copy_part "Chép code, đề và bộ test ($SIZE_CODE MB)" code "$APP.moi"
  copy_part "Chép thư viện Python ($SIZE_VENV MB)" venv "$APP.moi"
  copy_part "Chép lịch sử git ($SIZE_GIT MB)" git "$APP.moi"
  copy_part "Chép ảnh và file giao diện ($SIZE_WWW MB)" www "$WWW.moi"
  must "Tải máy chấm (chiếm khoảng $((SIZE_JUDGE / 1000)) GB)" wait_for_judge
  PULLING=
  must "Nhận database" get_database
  must "Đưa vào chỗ và nạp database" put_in_place
  must "Khởi động site" start_site
  step "Khởi động máy chấm" start_judge
  [ "$RESULT" != 0 ] || JUDGE_UP=1
  finish
  rm -f "$STATE/unfinished"
  if [ -n "$JUDGE_UP" ]; then
    tell "done" "Xong. Site và máy chấm đã chạy ở máy mới."
  else
    tell "done" "Xong. Site đã chạy ở máy mới, nhưng máy chấm thì chưa."
  fi
}

main "$@" </dev/null
exit
