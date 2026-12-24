"""
Zip files with a password. Python's own zipfile cannot write them, so this makes the one kind that the site needs: a
single file inside, encrypted with AES-256 (the "AE-2" format of https://www.winzip.com/en/support/aes-encryption/).
7-Zip, WinRAR and the file manager of Ubuntu open it. The old `unzip` does not.
"""

import hashlib
import hmac
import os
import struct

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes


def _encrypt(data, key):
    """AES in counter mode. The format counts from 1 with the lowest byte first, which modes.CTR does not do."""
    blocks = (len(data) + 15) // 16
    counters = b"".join(number.to_bytes(16, "little") for number in range(1, blocks + 1))
    stream = Cipher(algorithms.AES(key), modes.ECB()).encryptor().update(counters)[: len(data)]
    return (int.from_bytes(data, "big") ^ int.from_bytes(stream, "big")).to_bytes(len(data), "big")


def lock(name, data, password, made):
    """Return a zip file with `data` in it as the file `name`, dated `made`."""
    salt = os.urandom(16)
    keys = hashlib.pbkdf2_hmac("sha1", password.encode(), salt, 1000, 66)
    encrypted = _encrypt(data, keys[:32])
    seal = hmac.digest(keys[32:64], encrypted, "sha1")[:10]
    body = salt + keys[64:] + encrypted + seal

    name = name.encode()
    clock = made.hour << 11 | made.minute << 5 | made.second // 2
    day = (made.year - 1980) << 9 | made.month << 5 | made.day
    # AE-2 with a key of 256 bits, and the data is not compressed (it is a .gz already)
    extra = struct.pack("<HHH2sBH", 0x9901, 7, 2, b"AE", 3, 0)
    # Version, "encrypted", "see extra" instead of a method, time and day, no checksum in AE-2, sizes and lengths
    entry = struct.pack("<HHHHHIIIHH", 51, 1, 99, clock, day, 0, len(body), len(data), len(name), len(extra))
    file = b"PK\3\4" + entry + name + extra + body
    made_on_unix, private = 3 << 8 | 51, 0o100600 << 16
    index = b"PK\1\2" + struct.pack("<H", made_on_unix) + entry + struct.pack("<HHHII", 0, 0, 0, private, 0)
    index += name + extra
    return file + index + b"PK\5\6" + struct.pack("<HHHHIIH", 0, 0, 1, 1, len(index), len(file), 0)
