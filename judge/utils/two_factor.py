import base64
import json

from django.conf import settings
from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

PASSED = "2fa_passed"  # in the session of somebody who gave a code after the password
TRIES = 5
TRIES_SECONDS = 15 * 60


class WrongCode(Exception):
    """The text tells the person why the code was turned down."""


def is_pending(request):
    """Whether somebody logged in with the password and still owes the code."""
    profile = getattr(request.user, "profile", None)
    if profile is None or request.session.get(PASSED, False):
        return False
    # Without the setting nobody can use a security key, so they must not be asked for one
    return profile.is_totp_enabled or bool(profile.is_webauthn_enabled and settings.WEBAUTHN_RP_ID)


def use_code(profile, code):
    """
    Take a code of the app or a backup code, which is used up by this. Raises WrongCode if it is neither, or if there
    were too many wrong ones: a code of six digits could be guessed otherwise.
    """
    code = "".join((code or "").split()).upper()
    if not code:
        raise WrongCode(_("Enter a code."))
    tries = f"two-factor:tries:{profile.pk}"
    cache.add(tries, 0, TRIES_SECONDS)
    if cache.incr(tries) > TRIES:
        raise WrongCode(_("Too many wrong codes. Try again in 15 minutes."))
    if not (profile.check_totp_code(code) or profile.use_scratch_code(code)):
        raise WrongCode(_("This code is wrong or was used before."))
    cache.delete(tries)


def webauthn_encode(binary):
    return base64.urlsafe_b64encode(binary).decode("ascii").rstrip("=")


def webauthn_decode(text):
    text += "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text)


class WebAuthnJSONEncoder(json.JSONEncoder):
    def default(self, o):
        if isinstance(o, bytes):
            return {"_bytes": webauthn_encode(o)}
        return super().default(o)
