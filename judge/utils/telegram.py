"""The few things that the site asks of a Telegram bot, see https://core.telegram.org/bots/api."""

import requests
from django.utils.translation import gettext as _

API = "https://api.telegram.org"
MAX_FILE = 50_000_000  # bytes that a bot may send as one file


class TelegramError(Exception):
    """Its text is fit to be shown and logged. That of an error from requests is not, because it has the token in it."""


class TelegramUnavailable(TelegramError):
    """Nobody's fault here, so it is worth another try."""


def _explain(code, description):
    if code in (401, 404):
        return _("Telegram does not know this bot token.")
    if "chat not found" in description.lower():
        return _("The bot does not know this chat. Open the bot in Telegram, press Start, then find the chat again.")
    if code == 403:
        return _("The bot may not write to this chat. Open the bot in Telegram and press Start.")
    return _("Telegram refused: %s") % description


def call(token, method, files=None, **data):
    try:
        answer = requests.post(f"{API}/bot{token}/{method}", data=data, files=files, timeout=(5, 60)).json()
    except requests.RequestException:
        raise TelegramUnavailable(_("Could not reach Telegram.")) from None
    if answer.get("ok"):
        return answer["result"]
    code, description = answer.get("error_code", 0), answer.get("description", "")
    if code == 429 or code >= 500:
        raise TelegramUnavailable(_("Telegram is busy: %s") % description)
    raise TelegramError(_explain(code, description))


def find_chats(token):
    """The people and groups that the bot heard from in the last day, the latest first."""
    names = {}
    for update in call(token, "getUpdates", offset=-100):
        for event in update.values():
            if isinstance(event, dict) and "chat" in event:
                chat = event["chat"]
                person = " ".join(filter(None, (chat.get("first_name"), chat.get("last_name"))))
                names.pop(chat["id"], None)
                names[chat["id"]] = chat.get("title") or person or chat.get("username") or str(chat["id"])
    return [{"id": str(number), "name": name} for number, name in reversed(names.items())]
