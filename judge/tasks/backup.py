from celery import shared_task
from django.utils.translation import gettext as _

from judge import site_copy
from judge.backup import newest_dump, send_dump
from judge.models import SiteCopy
from judge.utils.celery import Progress

__all__ = ("make_site_copy", "send_newest_dump")


@shared_task
def send_newest_dump():
    send_dump(newest_dump())


class Stopped(Exception):
    pass


@shared_task(bind=True)
def make_site_copy(self, pk):
    copy = SiteCopy.objects.get(pk=pk)
    wanted = SiteCopy.objects.filter(pk=pk, problem="")  # empty once somebody has stopped it

    def report(done, total):
        if not wanted.exists():
            raise Stopped()
        progress = Progress(self, total >> 20, stage=_("Megabytes that have been packed"))
        progress.done = done >> 20

    try:
        left_out = site_copy.make(copy.name, copy.parts, report)
    except Stopped:
        return
    except Exception as error:
        wanted.update(problem=str(error) or type(error).__name__)
        raise
    file = site_copy.get_file(copy.name)
    problem = _("Not in the file, because only root may read it: %s") % ", ".join(left_out) if left_out else ""
    if wanted.update(size=file.stat().st_size, problem=problem):
        site_copy.clean_up(newest=file)
    else:
        file.unlink()
