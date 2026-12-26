"""How often somebody may enter a wrong password, so that passwords cannot be guessed by trying them all."""

import hashlib
from ipaddress import ip_address, ip_network

from django.core.cache import cache
from django.utils.translation import gettext_lazy as _

SECONDS = 15 * 60
# For one account from one address. The owner, who sits elsewhere, can still log in while somebody is guessing.
TRIES = 10
# For all accounts from one address. A whole class may share one, so this has to be generous.
TRIES_OF_ADDRESS = 100

TOO_MANY = _("Too many wrong passwords. Try again in 15 minutes.")


def _network(address):
    """One household gets a whole /64 of IPv6 addresses and could use a new one for every try."""
    try:
        if ip_address(address).version == 6:
            return str(ip_network((address, 64), strict=False))
    except ValueError:
        pass
    return address


class LoginTries:
    def __init__(self, request, username):
        from judge.middleware import get_client_ip  # the middleware needs parts of the site that load later

        network = _network(get_client_ip(request))
        account = hashlib.sha256(f"{username.casefold()}\n{network}".encode()).hexdigest()
        self.limits = {f"login:tries:{account}": TRIES, f"login:tries:{network}": TRIES_OF_ADDRESS}

    def are_used_up(self):
        used = cache.get_many(self.limits)
        return any(used.get(key, 0) >= limit for key, limit in self.limits.items())

    def add(self):
        for key in self.limits:
            cache.add(key, 0, SECONDS)
            try:
                cache.incr(key)
            except ValueError:  # it ran out just now
                cache.add(key, 1, SECONDS)

    def forget(self):
        """After the right password. What the address did to other accounts still counts."""
        cache.delete(next(iter(self.limits)))
