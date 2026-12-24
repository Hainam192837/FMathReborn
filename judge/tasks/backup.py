from celery import shared_task

from judge.backup import newest_dump, send_dump

__all__ = ("send_newest_dump",)


@shared_task
def send_newest_dump():
    send_dump(newest_dump())
