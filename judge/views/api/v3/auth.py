from ninja.errors import HttpError
from ninja.security import HttpBearer

from judge.views.api.v3.token import _verify_token


class JWTAuth(HttpBearer):
    def __call__(self, request):
        # None means there was no token at all, or authenticate() turned it down
        user = super().__call__(request)
        if user is None:
            raise HttpError(401, "Invalid or expired access token")
        return user

    def authenticate(self, request, token):
        return _verify_token(token, expected_type="access")
