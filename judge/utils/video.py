"""The videos of the site: where their files lie, and what an MP4 tells about itself."""

import os
import secrets
import struct

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.storage import FileSystemStorage
from django.utils.translation import gettext as _

# nginx and Cloudflare do not let more through
MAX_FILE_SIZE = 100 * 1024 * 1024
# What the pictures of an MP4 may be made with. Not every browser plays the others.
H264 = {b"avc1", b"avc3"}
# The boxes of an MP4 on the way to the ones that are read here
WITH_BOXES_INSIDE = {b"moov", b"trak", b"mdia", b"minf", b"stbl"}


def get_video_storage():
    return FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "videos"), base_url="/video-files/")


def new_video_name(video, filename):
    # A new name each time: browsers and Cloudflare keep these files for long
    return f"{video.slug}-{secrets.token_hex(4)}{os.path.splitext(filename)[1].lower()}"


def read_boxes(file, end):
    """An MP4 is made of boxes: (name, where the content starts, where it ends) for each of them up to `end`."""
    place = file.tell()
    while place + 8 <= end:
        file.seek(place)
        size, name = struct.unpack(">I4s", file.read(8))
        start = place + 8
        if size == 1:
            size, start = struct.unpack(">Q", file.read(8))[0], place + 16
        elif size == 0:
            size = end - place
        if not start - place <= size <= end - place:
            raise ValueError("A box that is larger than the file")
        yield name, start, place + size
        place += size


def find_boxes(file, end, wanted):
    for name, start, stop in read_boxes(file, end):
        file.seek(start)
        if name in wanted:
            yield name, file.read(min(stop - start, 64))
        elif name in WITH_BOXES_INSIDE:
            yield from find_boxes(file, stop, wanted)


def read_mp4(file):
    """How many seconds a film takes and whether it has sound. An error for the admin if some browser cannot play it."""
    if file.size > MAX_FILE_SIZE:
        raise ValidationError(_("This video is larger than 100 MB. Make it smaller."))
    seconds, made_with, has_sound = 0, set(), False
    try:
        file.seek(0)
        for name, content in find_boxes(file, file.size, {b"mvhd", b"hdlr", b"stsd"}):
            if name == b"mvhd":
                # The newer version of this box has room for longer films
                units, length = struct.unpack(*((">IQ", content[20:32]) if content[0] else (">II", content[12:20])))
                seconds = length / units
            elif name == b"hdlr":
                has_sound |= content[8:12] == b"soun"
            else:
                made_with.add(content[12:16])
    except (ValueError, IndexError, ZeroDivisionError, struct.error):
        seconds = 0
    finally:
        file.seek(0)
    if not seconds:
        raise ValidationError(_("This file is not an MP4 video, or it is broken."))
    if not made_with & H264:
        raise ValidationError(_("Not every browser can play this video. Export it again as MP4 with H.264."))
    return seconds, has_sound
