from django.contrib.auth.backends import ModelBackend
from django.core.exceptions import PermissionDenied

from judge.utils.login_limit import LoginTries


class CustomAuthBackend(ModelBackend):
    def user_can_authenticate(self, user):
        # Django also asks this for every page somebody opens, so an account that expires is out at once
        profile = getattr(user, "profile", None)
        return super().user_can_authenticate(user) and (profile is None or not profile.is_expired)

    def authenticate(self, request, username=None, password=None, **kwargs):
        if username is None or password is None or request is None:
            return super().authenticate(request, username=username, password=password, **kwargs)

        tries = LoginTries(request, username)
        if tries.are_used_up():
            # Unlike None this also keeps the other backends from trying
            raise PermissionDenied
        user = super().authenticate(request, username=username, password=password, **kwargs)
        if user is None:
            tries.add()
        else:
            tries.forget()
        return user
