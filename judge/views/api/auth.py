from django.conf import settings
from django.contrib.auth import authenticate
from django.core.exceptions import ImproperlyConfigured
from django.utils.translation import gettext as _
from ninja.errors import HttpError

from judge.utils.two_factor import WrongCode, use_code


def get_jwt_secret() -> str:
    secret = getattr(settings, "DMOJ_API_JWT_SECRET_KEY", None)
    if not secret:
        raise ImproperlyConfigured("DMOJ_API_JWT_SECRET_KEY must be configured")
    return secret


def log_in(request, payload):
    """
    The person whose name and password these are. With two-factor login a program has to send the code too, otherwise
    whoever has only the password would get in through the API.
    """
    from judge.views.api.v3.errors import ApiProblem  # api.v3 needs this module itself

    user = authenticate(request, username=payload.username, password=payload.password)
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
