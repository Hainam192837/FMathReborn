from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseRedirect, JsonResponse
from django.urls import path, reverse_lazy
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_POST

from judge.backup import newest_dump
from judge.models import TelegramBackup
from judge.tasks import send_newest_dump
from judge.utils.celery import redirect_to_task_status
from judge.utils.telegram import TelegramError, find_chats

SEND = "_send"  # the button that saves and then sends the newest dump

# When a page fails, Django mails the posted form to the admins
hide_secrets = method_decorator(sensitive_post_parameters("bot_token", "zip_password"))


def secret_input():
    # A text field behind dots (admin-ui.js), because browsers want to fill in and save what is in a password field.
    return forms.TextInput(
        attrs={
            "class": "vTextField is-secret",
            "autocomplete": "off",
            "spellcheck": "false",
            "data-secret": "",
            "data-show": gettext_lazy("Show"),
            "data-hide": gettext_lazy("Hide"),
        }
    )


class TelegramBackupForm(forms.ModelForm):
    class Meta:
        model = TelegramBackup
        fields = ("bot_token", "chat_id", "zip_password", "enabled")
        widgets = {
            "bot_token": secret_input(),
            "chat_id": forms.TextInput(
                attrs={
                    "class": "vTextField",
                    "autocomplete": "off",
                    "data-find-chat": gettext_lazy("Find chat"),
                    "data-url": reverse_lazy("admin:judge_telegrambackup_find_chat"),
                    "data-failed": gettext_lazy("Could not ask the server. Try again."),
                }
            ),
            "zip_password": secret_input(),
        }
        help_texts = {
            "bot_token": gettext_lazy(
                "Send /newbot to @BotFather in Telegram and paste the token that it answers with."
            ),
            "chat_id": gettext_lazy("Open your new bot in Telegram, press Start, then find the chat here."),
            "zip_password": gettext_lazy(
                "At least 10 letters, digits or symbols. Write it down somewhere else too: without it nobody can open "
                "the files, and if this server is lost it cannot be looked up here."
            ),
            "enabled": gettext_lazy("The server dumps the database at 3 in the morning, then the bot sends it."),
        }

    def clean(self):
        data = super().clean()
        if data.get("enabled") or SEND in self.data:
            for name in ("bot_token", "chat_id", "zip_password"):
                if name not in self.errors and not data[name]:
                    self.add_error(name, _("The bot cannot send anything without this."))
        return data


class TelegramBackupAdmin(admin.ModelAdmin):
    """The page of the only row. Who may change it can have the whole database sent to them, hence superusers only."""

    form = TelegramBackupForm
    fieldsets = (
        (gettext_lazy("Bot"), {"fields": ("bot_token", "chat_id")}),
        (gettext_lazy("What it sends"), {"fields": ("zip_password", "enabled")}),
    )

    def has_module_permission(self, request):
        return request.user.is_active and request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_change_permission(self, request, obj=None):
        return self.has_module_permission(request)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_urls(self):
        find = self.admin_site.admin_view(self.find_chat_view)
        return [path("find-chat/", find, name="judge_telegrambackup_find_chat"), *super().get_urls()]

    def changelist_view(self, request, extra_context=None):
        return self.changeform_view(request, str(TelegramBackup.load().pk), extra_context=extra_context)

    @hide_secrets
    def changeform_view(self, *args, **kwargs):
        return super().changeform_view(*args, **kwargs)

    @hide_secrets
    @method_decorator(require_POST)
    def find_chat_view(self, request):
        if not self.has_change_permission(request):
            raise PermissionDenied()
        field = TelegramBackup._meta.get_field("bot_token")
        try:
            token = field.clean(request.POST.get("bot_token", "").strip(), None)
            chats = find_chats(token) if token else None
        except forms.ValidationError as error:
            return JsonResponse({"problem": error.messages[0]})
        except TelegramError as error:
            return JsonResponse({"problem": str(error)})
        if chats is None:
            return JsonResponse({"problem": _("Fill in the bot token first.")})
        if not chats:
            return JsonResponse(
                {"problem": _("Nobody has written to this bot yet. Open it in Telegram, press Start, then try again.")}
            )
        return JsonResponse({"chats": chats})

    def response_change(self, request, obj):
        if SEND in request.POST:
            if newest_dump() is not None:
                return redirect_to_task_status(
                    send_newest_dump.delay(), message=_("Sending the newest dump by Telegram"), redirect=request.path
                )
            self.message_user(request, _("Saved, but there is no dump on the server yet."), messages.WARNING)
        elif obj.enabled:
            self.message_user(request, _("Saved. The bot sends a dump every night."), messages.SUCCESS)
        else:
            self.message_user(request, _("Saved. Nothing is sent as long as this is off."), messages.SUCCESS)
        return HttpResponseRedirect(request.path)
