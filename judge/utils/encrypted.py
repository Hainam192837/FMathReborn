import base64
import logging

from cryptography.fernet import Fernet, InvalidToken
from django.db import models
from django.utils.crypto import salted_hmac

logger = logging.getLogger("judge.encrypted")


def _fernet():
    # The key comes from SECRET_KEY, which is not in the database, so a dump of the database does not give the text away
    return Fernet(base64.urlsafe_b64encode(salted_hmac("judge.encrypted", "", algorithm="sha256").digest()))


class EncryptedTextField(models.TextField):
    """Text that is stored encrypted. It cannot be searched, because the same text looks different every time."""

    def get_db_prep_save(self, value, connection):
        if value is not None:
            value = _fernet().encrypt(str(value).encode()).decode("ascii")
        return super().get_db_prep_save(value, connection)

    def from_db_value(self, value, expression, connection):
        if value is None:
            return None
        try:
            return _fernet().decrypt(value.encode()).decode()
        except InvalidToken:
            # SECRET_KEY is another one than when this was written. Pages with this row still have to work.
            logger.error("Cannot decrypt %s", self)
            return None
