#!/usr/bin/python3 -IB
"""Close the site for maintenance and open it again.

`sudo fmath-bao-tri bat` shows every visitor the page "FMath đang bảo trì" and stops the site.
`sudo fmath-bao-tri tat` starts the site and lets visitors in again as soon as it answers.
"""

import argparse
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fmath_server as server
from fmath_server import say


def without_accents(word):
    """People may well type "bật" and "tắt"."""
    return "".join(letter for letter in unicodedata.normalize("NFD", word) if not unicodedata.combining(letter))


def main():
    parser = argparse.ArgumentParser(
        prog="fmath-bao-tri",
        description='Đóng site để bảo trì, khách thấy trang "FMath đang bảo trì". Không ghi gì: xem site mở hay đóng.',
        add_help=False,
    )
    parser.add_argument("-h", "--help", action="help", help="xem hướng dẫn này")
    parser.add_argument(
        "action",
        nargs="?",
        type=without_accents,
        choices=["bat", "tat"],
        metavar="bat | tat",
        help="bat: bật bảo trì, web tắt; tat: tắt bảo trì, web chạy lại",
    )
    action = parser.parse_args().action

    def work():
        if action is None:
            if server.is_closed():
                since = time.strftime("%H:%M ngày %d/%m/%Y", time.localtime(server.CLOSED.stat().st_mtime))
                say(f'Site đang đóng từ {since}, khách thấy trang "FMath đang bảo trì".')
                say("Mở lại: sudo fmath-bao-tri tat")
            else:
                say("Site đang mở. Đóng để bảo trì: sudo fmath-bao-tri bat")
            return
        with server.alone():
            if action == "tat":
                say("Đang bật lại site…")
                server.open_site()
                say(f"Site đã mở lại: https://{server.domain()}")
                return
            name = server.database()[0]
            for contest in server.contests_now(name):
                say(f"Lưu ý: cuộc thi {contest} đang diễn ra")
            server.close_site(name)
            say("Web đã tắt. Mở lại: sudo fmath-bao-tri tat")

    server.start("fmath-bao-tri", work)


if __name__ == "__main__":
    main()
