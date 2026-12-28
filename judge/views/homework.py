import functools
from datetime import timedelta
from urllib.parse import quote

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import F, Q, Value
from django.db.models.functions import Replace
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from judge.forms import HomeworkForm
from judge.models import Homework, Organization, PathStage, ProblemGroup, ProblemType
from judge.utils.homework import Result, get_open_problems, get_problems, get_results, get_students
from judge.utils.strings import safe_int_or_none

PICKER_LENGTH = 30


def can_teach(user, organization):
    """Whether somebody may give homework to this organization and see what its members have done."""
    if not user.is_authenticated:
        return False
    if user.has_perm("judge.edit_all_organization"):
        return True
    return organization.admins.filter(id=user.profile.id).exists()


def in_organization(for_teachers):
    """Gives the view the organization of the address instead of its number. To everybody else the page is not there."""

    def decorator(view):
        @login_required
        @functools.wraps(view)
        def wrapper(request, pk, slug, **kwargs):
            organization = get_object_or_404(Organization, pk=pk)
            teaches = can_teach(request.user, organization)
            if organization.is_hidden and not request.user.is_superuser:
                raise Http404()
            if not teaches and (for_teachers or request.profile not in organization):
                raise Http404()
            if "homework" in kwargs:
                kwargs["homework"] = get_object_or_404(Homework, id=kwargs["homework"], organization=organization)
            return view(request, organization, teaches=teaches, **kwargs)

        return wrapper

    return decorator


@in_organization(for_teachers=False)
def homework_detail(request, organization, homework, teaches):
    problems = list(get_problems(homework))
    students = get_students(organization) if teaches else []
    results = get_results(homework, [request.profile, *students])
    nothing = Result()
    rows = [(student, [results.get((student.id, problem.id), nothing) for problem in problems]) for student in students]
    done = ("solved", "late")
    return render(
        request,
        "homework/detail.html",
        {
            "title": homework.title,
            "nav_tag": "organization",
            "organization": organization,
            "homework": homework,
            "teaches": teaches,
            # A teacher who is not in the organization has nothing to hand in
            "own": [(problem, results.get((request.profile.id, problem.id), nothing)) for problem in problems],
            "problems": problems,
            "rows": rows,
            "solved_by": [sum(row[place].state in done for _, row in rows) for place in range(len(problems))],
            "finished": sum(all(result.state in done for result in row) for _, row in rows),
        },
    )


@in_organization(for_teachers=True)
def homework_table(request, organization, homework, teaches):
    """The results as an Excel file: for every problem how many of 100 percent somebody had at the deadline."""
    problems = list(get_problems(homework))
    students = get_students(organization)
    results = get_results(homework, students)

    book = Workbook()
    sheet = book.active
    sheet.title = _("Homework")
    sheet.append(
        [_("Name"), _("Username"), *(problem.name for problem in problems), _("Solved in time"), _("Solved late")]
    )
    for student in students:
        row = [results.get((student.id, problem.id), Result()) for problem in problems]
        sheet.append(
            [
                # Excel refuses control characters, a form of the site does not
                ILLEGAL_CHARACTERS_RE.sub("", student.name or ""),
                student.user.username,
                *(result.percent if result.state else None for result in row),
                sum(result.state == "solved" for result in row),
                sum(result.state == "late" for result in row),
            ]
        )
    for cells in sheet.iter_rows():
        for cell in cells:
            # A name that starts with = would become a formula
            if isinstance(cell.value, str):
                cell.data_type = "s"
    for cell in sheet[1]:
        cell.font = Font(bold=True)
        sheet.column_dimensions[get_column_letter(cell.column)].width = 28 if cell.column == 1 else 16
    sheet.freeze_panes = "C2"

    response = HttpResponse(content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    response["Content-Disposition"] = f"attachment; filename*=UTF-8''{quote(homework.title)}.xlsx"
    book.save(response)
    return response


def edit(request, organization, homework, title):
    if request.method == "POST":
        form = HomeworkForm(request.POST, instance=homework, organization=organization)
        if form.is_valid():
            homework = form.save(commit=False)
            homework.organization = organization
            if homework.pk is None:
                homework.author = request.profile
            homework.save()
            form.save_m2m()
            messages.success(request, _("Saved. Everybody in %(name)s sees it now.") % {"name": organization.name})
            return HttpResponseRedirect(homework.get_absolute_url())
        ids = [number for number in map(safe_int_or_none, request.POST.getlist("problems")) if number is not None]
        chosen = get_open_problems(organization).filter(id__in=ids)
    else:
        # The end of the day in a week: most deadlines are the end of some day
        deadline = timezone.localtime() + timedelta(days=7)
        initial = {} if homework else {"deadline": deadline.replace(hour=23, minute=59, second=0, microsecond=0)}
        form = HomeworkForm(instance=homework, initial=initial, organization=organization)
        chosen = homework.problems.all() if homework else []
    return render(
        request,
        "homework/edit.html",
        {
            "title": title,
            "nav_tag": "organization",
            "organization": organization,
            "homework": homework,
            "form": form,
            "chosen": sorted(chosen, key=lambda problem: (problem.points, problem.code)),
            "topics": ProblemType.objects.filter(priority=True),
            "levels": ProblemGroup.objects.all(),
            "stages": PathStage.objects.filter(visible=True),
        },
    )


@in_organization(for_teachers=True)
def homework_create(request, organization, teaches):
    return edit(request, organization, None, _("Give homework to %(name)s") % {"name": organization.name})


@in_organization(for_teachers=True)
def homework_edit(request, organization, homework, teaches):
    return edit(request, organization, homework, _("Edit homework"))


@require_POST
@in_organization(for_teachers=True)
def homework_delete(request, organization, homework, teaches):
    homework.delete()
    messages.success(request, _("The homework is deleted. The submissions of the members are still there."))
    return HttpResponseRedirect(organization.get_absolute_url())


@in_organization(for_teachers=True)
def homework_problems(request, organization, teaches):
    """What the search of the form finds, from easy to hard."""
    # For the database a and á are the same letter, but d and đ are not: then "doan" would not find "Đoạn"
    plain_name = Replace(Replace(F("name"), Value("đ"), Value("d")), Value("Đ"), Value("d"))
    problems = get_open_problems(organization).annotate(plain_name=plain_name)
    for word in request.GET.get("term", "").replace("đ", "d").replace("Đ", "d").split():
        problems = problems.filter(Q(plain_name__icontains=word) | Q(code__icontains=word))
    for name, lookup in (("topic", "types"), ("level", "group"), ("stage", "path_stages")):
        number = safe_int_or_none(request.GET.get(name))
        if number is not None:
            problems = problems.filter(**{lookup: number})
    found = list(problems.select_related("group").order_by("points", "code")[: PICKER_LENGTH + 1])
    return JsonResponse(
        {
            "problems": [
                {
                    "id": problem.id,
                    "code": problem.code,
                    "name": problem.name,
                    "points": f"{problem.points:g}",
                    "level": problem.group.full_name if problem.group else "",
                }
                for problem in found[:PICKER_LENGTH]
            ],
            "has_more": len(found) > PICKER_LENGTH,
        }
    )
