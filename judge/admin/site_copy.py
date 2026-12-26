from functools import partial
from uuid import uuid4

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.translation import gettext as _
from django.utils.translation import gettext_lazy
from django.views.decorators.http import require_POST

from judge import site_copy
from judge.admin.locked import LockedAdmin
from judge.models import SiteCopy
from judge.tasks import make_site_copy
from judge.utils.celery import task_status_url_by_id

SALT = "judge.admin.site_copy"
SHOWN = 10  # rows of the log

PARTS = {
    "code": (
        gettext_lazy("Source code and settings"),
        gettext_lazy(
            "The project folder as it runs here, with secret_settings.py, the model solutions and everything else that "
            "git ignores. Also the settings of nginx, systemd and the judge."
        ),
    ),
    "tests": (gettext_lazy("Tests of the problems"), gettext_lazy("The folder tmpdata/problems.")),
    "git": (gettext_lazy("Git history"), gettext_lazy("The folder .git, also with what was never pushed to GitHub.")),
    "libraries": (
        gettext_lazy("Installed libraries"),
        gettext_lazy("The folders .venv and node_modules. They can be installed again."),
    ),
    "data": (
        gettext_lazy("Database and uploaded files"),
        gettext_lazy("As they are at that moment, with the email addresses and encrypted passwords of the members."),
    ),
}


class SiteCopyAdmin(LockedAdmin):
    """
    Has the whole site packed into one file and hands it out, to the super admin only (see super_admin_only). The model
    is the log of these files.
    """

    title = gettext_lazy("Download the whole site")
    unlock_reason = gettext_lazy(
        "Whoever gets in here can take along everything on the site, passwords and keys too, so it asks for your "
        "password again. It closes after 30 minutes without use."
    )
    unlock_button = gettext_lazy("Continue")

    def get_urls(self):
        page = self.locked_path
        return [
            page("", self.page_view, "changelist"),
            page("make/", self.make_view, "make"),
            page("<int:pk>/delete/", self.delete_view, "delete"),
            page("lock/", self.lock_view, "lock", ask=False),
            path("file/<str:key>/", self.admin_site.admin_view(self.file_view), name="judge_sitecopy_file"),
        ]

    def go_back(self):
        return HttpResponseRedirect(reverse("admin:judge_sitecopy_changelist"))

    def get_progress_url(self, copy):
        back = reverse("admin:judge_sitecopy_changelist")
        return task_status_url_by_id(copy.task_id, message=_("Packing the whole site"), redirect=back)

    def page_view(self, request):
        site_copy.clean_up()
        copies = list(SiteCopy.objects.select_related("user")[:SHOWN])
        for copy in copies:
            copy.part_names = [PARTS[part][0] for part in ("code", *copy.parts)]
        running = next((copy for copy in copies if copy.is_running), None)
        ready = next((copy for copy in copies if copy.is_there), None)
        sizes = site_copy.measure()
        return self.render(
            request,
            "page",
            title=self.title,
            parts=[{"key": key, "name": name, "text": text, "size": sizes[key]} for key, (name, text) in PARTS.items()],
            running=running,
            progress_url=self.get_progress_url(running) if running else "",
            ready=ready,
            file_url=reverse("admin:judge_sitecopy_file", args=[signing.dumps(ready.pk, salt=SALT)]) if ready else "",
            copies=copies,
        )

    @method_decorator(require_POST)
    def make_view(self, request):
        with transaction.atomic():
            # A second click waits here for the first one, and then leads to the same file
            get_user_model().objects.select_for_update().get(pk=request.user.pk)
            copy = next((copy for copy in SiteCopy.objects.filter(size=None, problem="") if copy.is_running), None)
            if copy is None:
                copy = SiteCopy.objects.create(
                    name=f"fmath-{timezone.localtime():%Y%m%d-%H%M%S}",
                    user=request.user,
                    parts=[part for part in site_copy.PARTS if part in request.POST.getlist("part")],
                    task_id=str(uuid4()),
                )
                transaction.on_commit(partial(make_site_copy.apply_async, (copy.pk,), task_id=copy.task_id))
        return HttpResponseRedirect(self.get_progress_url(copy))

    @method_decorator(require_POST)
    def delete_view(self, request, pk):
        copy = get_object_or_404(SiteCopy, pk=pk)
        # The task that makes the file looks at this and stops
        if SiteCopy.objects.filter(pk=pk, size=None, problem="").update(problem=_("Stopped.")):
            messages.success(request, _("Packing has been stopped."))
        else:
            site_copy.get_file(copy.name).unlink(missing_ok=True)
            messages.success(request, _("The file has been deleted from the server."))
        return self.go_back()

    def file_view(self, request, key):
        """
        Without guard(): a browser that goes on with a broken download does not say that it opens a page, and the lock
        may have closed meanwhile. Instead the address has a signature. Only the locked page shows it, so that a script
        on another page can neither read nor guess it.
        """
        if not self.has_view_permission(request):
            raise PermissionDenied()
        try:
            copy = get_object_or_404(SiteCopy, pk=signing.loads(key, salt=SALT, max_age=site_copy.KEEP_SECONDS))
        except signing.BadSignature:
            raise Http404()
        if not copy.is_there:
            messages.warning(request, _("This file has been deleted from the server. Pack a new one."))
            return self.go_back()
        SiteCopy.objects.filter(pk=copy.pk).update(downloaded_on=timezone.now())
        file = site_copy.get_file(copy.name)
        if not settings.SITE_COPY_INTERNAL:
            return FileResponse(open(file, "rb"), as_attachment=True, filename=file.name)
        # nginx sends the file, so that nothing here is busy for as long as that takes
        response = HttpResponse(content_type="application/zip")
        response["Content-Disposition"] = f'attachment; filename="{file.name}"'
        response["X-Accel-Redirect"] = settings.SITE_COPY_INTERNAL + file.name
        return response
