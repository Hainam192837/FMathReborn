"""The picture a person puts on their profile. Whatever they send is drawn anew as a small square, so nothing
else in the file (a place from the camera, a script) reaches the visitors."""

import os
import secrets
import warnings
from io import BytesIO

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from django.utils.translation import gettext as _
from PIL import Image, ImageOps

FORMATS = ("JPEG", "PNG", "WEBP", "GIF")
MAX_FILE_SIZE = 10 * 1024 * 1024
# More would take too much memory to open. JPEG files open smaller than they are, so photos of any phone fit.
MAX_PIXELS = 25_000_000
SIDE = 384


def get_avatar_storage():
    return FileSystemStorage(location=os.path.join(settings.MEDIA_ROOT, "avatars"), base_url="/avatars/")


def avatar_url(name):
    return get_avatar_storage().url(name)


def new_avatar_name(profile, filename):
    # A new name each time: browsers and Cloudflare keep these files for long
    return f"{secrets.token_hex(12)}.webp"


def cut(picture, crop):
    """The square that the person chose: where it starts and its side, as parts of the width, height and short side."""
    if crop is None:
        return ImageOps.fit(picture, (SIDE, SIDE), Image.Resampling.LANCZOS)
    x, y, part = crop
    side = max(1, min(1, part) * min(picture.size))
    left = min(max(0, x * picture.width), picture.width - side)
    top = min(max(0, y * picture.height), picture.height - side)
    return picture.resize((SIDE, SIDE), Image.Resampling.LANCZOS, box=(left, top, left + side, top + side))


def make_avatar(upload, crop=None):
    if upload.size > MAX_FILE_SIZE:
        raise ValidationError(_("This picture is larger than 10 MB. Choose a smaller one."))
    try:
        with warnings.catch_warnings():
            # The size is checked below
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            with Image.open(upload, formats=FORMATS) as picture:
                picture.draft("RGB", (SIDE * 4, SIDE * 4))
                if picture.width * picture.height > MAX_PIXELS:
                    raise ValidationError(_("This picture has too many pixels. Make it smaller and try again."))
                picture = ImageOps.exif_transpose(picture)
                see_through = "A" in picture.getbands() or "transparency" in picture.info
                picture = cut(picture.convert("RGBA" if see_through else "RGB"), crop)
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValidationError(
            _("This file is not a picture that can be used. Choose a JPG, PNG, WebP or GIF.")
        ) from error
    result = BytesIO()
    picture.save(result, "WEBP", quality=86)
    return ContentFile(result.getvalue())
