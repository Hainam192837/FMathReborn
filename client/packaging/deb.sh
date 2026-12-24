#!/bin/sh
# Packs a built program into a .deb:   packaging/deb.sh PROGRAM FOLDER
# It runs on the version of Ubuntu it was built on, and on later ones.
set -eu
program=$(realpath "$1")
mkdir -p "$2"
folder=$(realpath "$2")
here=$(cd "$(dirname "$0")/.." && pwd)
logo=${FMATH_ROOT:-$here/..}/resources/logo
version=$(sed -n 's/^version = "\(.*\)"/\1/p' "$here/src-tauri/Cargo.toml" | head -1)

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
root=$work/root
install -D -m 755 "$program" "$root/usr/bin/fmath-code"
install -D -m 644 "$here/packaging/fmath-code.desktop" "$root/usr/share/applications/fmath-code.desktop"
install -D -m 644 "$logo/icon.svg" "$root/usr/share/icons/hicolor/scalable/apps/fmath-code.svg"
install -D -m 644 "$here/src-tauri/icons/icon.png" "$root/usr/share/icons/hicolor/512x512/apps/fmath-code.png"
doc=$root/usr/share/doc/fmath-code
mkdir -p "$doc"
cp "$here"/ui/vendor/licenses/* "$doc/"
chmod 644 "$doc"/*
printf 'FMath Code\nhttps://github.com/Hainam192837/FMathReborn\nLicense: AGPL-3.0-only\n' > "$doc/copyright"

# Asks the program itself which libraries it needs
mkdir "$work/debian"
printf 'Source: fmath-code\n\nPackage: fmath-code\nArchitecture: any\n' > "$work/debian/control"
needs=$(cd "$work" && dpkg-shlibdeps -O "$root/usr/bin/fmath-code" 2>/dev/null | sed -n 's/^shlibs:Depends=//p')
[ -n "$needs" ]

mkdir "$root/DEBIAN"
cat > "$root/DEBIAN/control" <<CONTROL
Package: fmath-code
Version: $version
Architecture: $(dpkg --print-architecture)
Maintainer: FMath <noreply@hnpct.io.vn>
Installed-Size: $(du -sk "$root/usr" | cut -f1)
Depends: $needs, fontconfig
Recommends: g++
Suggests: python3, fpc, default-jdk
Section: education
Priority: optional
Homepage: https://hnpct.io.vn
Description: Làm bài và nộp bài trên FMath ngay từ máy tính
 Đọc đề, viết code, chạy thử với test mẫu, đối chiếu hai lời giải và nộp bài
 cho máy chấm của FMath trong một cửa sổ. Code nháp nằm trên máy của bạn.
CONTROL
dpkg-deb --root-owner-group -Zxz --build "$root" "$folder/fmath-code_${version}_$(dpkg --print-architecture).deb"
