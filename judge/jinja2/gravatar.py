import hashlib

from django.contrib.auth.models import AbstractUser
from django.utils.http import urlencode

from judge.jinja2 import registry
from judge.models import Profile
from judge.utils.avatar import avatar_url
from judge.utils.unicode import utf8bytes


@registry.function
def gravatar(email, size=80, default=None):
    """The picture of a person: their own if they have put one here, else the one from Gravatar."""
    profile = getattr(email, "profile", None) if isinstance(email, AbstractUser) else email
    if isinstance(profile, Profile) and profile.avatar and not profile.mute:
        return avatar_url(profile.avatar.name)
    if isinstance(email, Profile):
        if default is None:
            default = email.mute
        email = email.user.email
    elif isinstance(email, AbstractUser):
        email = email.email

    gravatar_url = "https://www.gravatar.com/avatar/" + hashlib.md5(utf8bytes(email.strip().lower())).hexdigest() + "?"
    args = {"d": "identicon", "s": str(size)}
    if default:
        args["f"] = "y"
    gravatar_url += urlencode(args)
    return gravatar_url
