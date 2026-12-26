import hashlib

import jwt
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.cache import cache
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from judge.utils.login_limit import TOO_MANY, LoginTries
from judge.utils.two_factor import WrongCode, use_code

# All versions of the API sign their tokens with the same key, so a token of one works in the others. Whoever logs out
# in one must be out everywhere.
BLACKLISTS = ("api_app_v2", "api_app_v3")


def get_jwt_secret() -> str:
    secret = getattr(settings, "DMOJ_API_JWT_SECRET_KEY", None)
    if not secret:
        raise ImproperlyConfigured("DMOJ_API_JWT_SECRET_KEY must be configured")
    return secret


def token_blacklist_key(version, token):
    return f"{version}:blacklist:{hashlib.sha256(token.encode()).hexdigest()}"


def is_token_blacklisted(token):
    return bool(cache.get_many([token_blacklist_key(version, token) for version in BLACKLISTS]))


def password_stamp(user) -> str:
    """Changes with the password, so that a new password also ends the sessions of programs that kept a token."""
    return user.get_session_auth_hash()[:16]


def get_token_owner(token, expected_type, key, algorithm="HS256"):
    """Whose token this is, or None if it does not count (any more)."""
    if is_token_blacklisted(token):
        return None
    try:
        payload = jwt.decode(token, key, algorithms=[algorithm])
    except jwt.InvalidTokenError:
        return None
    if payload.get("type") != expected_type or payload.get("sub") is None:
        return None

    user = get_user_model().objects.filter(id=payload["sub"], is_active=True).select_related("profile").first()
    if user is None or payload.get("pwd") != password_stamp(user) or user.profile.is_expired:
        return None
    return user


def log_in(request, payload):
    """
    The person whose name and password these are. With two-factor login a program has to send the code too, otherwise
    whoever has only the password would get in through the API.
    """
    from judge.views.api.v3.errors import ApiProblem  # api.v3 needs this module itself

    user = authenticate(request, username=payload.username, password=payload.password)
    if user is None and LoginTries(request, payload.username).are_used_up():
        raise ApiProblem(429, "too_many_tries", str(TOO_MANY))
    if user is None or not user.is_active:
        raise HttpError(401, "Invalid credentials")
    profile = getattr(user, "profile", None)
    if profile is not None and profile.is_totp_enabled:
        if not payload.code:
            text = _("This account uses two-factor login. If the program does not ask for the code, update it.")
            raise ApiProblem(403, "two_factor_required", text)
        try:
            use_code(profile, payload.code)
        except WrongCode as problem:
            raise ApiProblem(403, "two_factor_wrong", str(problem))
    return user
