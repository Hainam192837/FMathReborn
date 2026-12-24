from django.shortcuts import render
from django.utils.translation import gettext as _

from judge import client_app


def about(request):
    return render(
        request,
        "about/about.html",
        {
            "title": _("About"),
        },
    )


def custom_checker_sample(request):
    return render(
        request,
        "about/custom-checker-sample.html",
        {
            "title": _("Custom Checker Sample"),
        },
    )


def download(request):
    return render(
        request,
        "about/download.html",
        {
            "title": _("Download FMath Code"),
            "nav_tag": "download",
            "meta_description": "Tải FMath Code cho Windows, macOS và Ubuntu: đọc đề, viết code, chạy thử và nộp bài.",
            "client_version": client_app.LATEST,
            "releases": client_app.RELEASES,
            "files": {
                system: {"name": client_app.file_name(system), "url": client_app.download_url(system)}
                for system in client_app.FILES
            },
        },
    )
