"""What FMath Code, the desktop program in client/, asks for. Everything needs a token except /client/info."""

from typing import Literal

from django.core.paginator import Paginator
from django.db.models import Count, Prefetch
from django.http import HttpResponse
from django.utils import timezone
from ninja import Field, Query, Router, Schema
from unidecode import unidecode

from judge.models import (
    Contest,
    ContestParticipation,
    ContestProblem,
    ContestSubmission,
    Language,
    Problem,
    ProblemGroup,
    ProblemType,
    Profile,
    Submission,
)
from judge.themes import get_active_theme
from judge.utils.problems import (
    contest_attempted_ids,
    contest_completed_ids,
    user_attempted_ids,
    user_completed_ids,
)
from judge.views.api.v3.errors import ApiProblem
from judge.views.api.v3.permissions import require_authenticated
from judge.views.api.v3.serializers.client import (
    serialize_contest_problem_row,
    serialize_contest_row,
    serialize_language,
    serialize_participation,
    serialize_person,
    serialize_problem_row,
    serialize_statement,
    serialize_submission,
    serialize_submission_row,
)
from judge.views.api.v3.serializers.contests import serialize_leaderboard_entry
from judge.views.api.v3.serializers.users import serialize_profile_summary
from judge.views.api.v3.services.contests import enter_contest, exit_contest, get_visible_ranking
from judge.views.api.v3.services.statements import render_statement
from judge.views.api.v3.services.submissions import can_open_contest_problem, submissions_left, submit_solution

router = Router(tags=["client"])

# Raise LATEST when a new version is published; programs older than OLDEST ask to be updated before they go on
CLIENT_VERSIONS = {"latest": "1.0.0", "oldest": "1.0.0"}


class PageFilters(Schema):
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=100)


class ProblemFilters(PageFilters):
    search: str = ""
    type: int | None = None
    group: int | None = None
    state: Literal["", "new", "tried", "solved"] = ""
    sort: Literal["code", "name", "points", "-points", "-ac_rate", "ac_rate", "-user_count"] = "code"


class SubmissionFilters(PageFilters):
    problem: str | None = None
    contest: str | None = None
    order: int | None = None
    result: str | None = None


class ContestFilters(PageFilters):
    search: str = ""


class PeopleFilters(PageFilters):
    search: str = ""


class SolutionSchema(Schema):
    language: str
    source: str


class JoinSchema(Schema):
    access_code: str | None = None


def cut_page(queryset, filters):
    paginator = Paginator(queryset, filters.page_size)
    page = paginator.get_page(filters.page)
    return page, {"count": paginator.count, "page": page.number, "pages": paginator.num_pages}


def search_ids(queryset, search, *fields):
    """The rows that contain every word of the search. Accents do not matter: "doan con" finds "Đoạn con"."""
    words = unidecode(search).lower().split()
    found = []
    for row_id, *texts in queryset.values_list("id", *fields):
        text = unidecode(" ".join(filter(None, texts))).lower()
        if all(word in text for word in words):
            found.append(row_id)
    return found


def now():
    return timezone.now().isoformat()


def base_url(request):
    return request.build_absolute_uri("/")


@router.get("/info", auth=None)
def info(request, response: HttpResponse):
    response["Cache-Control"] = "no-store"
    return {"now": now(), "theme": get_active_theme().slug, "versions": CLIENT_VERSIONS}


@router.get("/start")
def start(request):
    """All that the program needs right after it opens."""
    user = require_authenticated(request)
    visible = Problem.get_visible_problems(user).values("id")
    types = ProblemType.objects.filter(problem__in=visible).annotate(count=Count("problem", distinct=True))
    groups = ProblemGroup.objects.filter(problem__in=visible).annotate(count=Count("problem", distinct=True))
    return {
        "now": now(),
        "theme": get_active_theme().slug,
        "versions": CLIENT_VERSIONS,
        "user": serialize_person(user.profile),
        "languages": [
            serialize_language(language)
            for language in Language.objects.filter(judges__online=True, file_only=False).distinct().order_by("name")
        ],
        "default_language": user.profile.language.key if user.profile.language_id else None,
        "types": [{"id": row.id, "name": row.full_name, "count": row.count} for row in types.order_by("full_name")],
        "groups": [{"id": row.id, "name": row.full_name, "count": row.count} for row in groups.order_by("full_name")],
    }


# ---------------------------------------------------------------------------------------------------------- problems


@router.get("/problems")
def list_problems(request, filters: Query[ProblemFilters]):
    user = require_authenticated(request)
    solved, tried = user_completed_ids(user.profile), user_attempted_ids(user.profile)
    queryset = Problem.get_visible_problems(user)
    if filters.search.strip():
        queryset = queryset.filter(id__in=search_ids(queryset, filters.search, "code", "name"))
    if filters.type is not None:
        queryset = queryset.filter(types=filters.type)
    if filters.group is not None:
        queryset = queryset.filter(group=filters.group)
    if filters.state == "solved":
        queryset = queryset.filter(id__in=solved)
    elif filters.state == "tried":
        queryset = queryset.filter(id__in=tried)
    elif filters.state == "new":
        queryset = queryset.exclude(id__in=solved | set(tried))

    queryset = queryset.select_related("group").prefetch_related("types").order_by(filters.sort, "code").distinct()
    page, position = cut_page(queryset, filters)
    return {**position, "items": [serialize_problem_row(problem, solved, tried) for problem in page]}


def find_problem(code, user):
    # The website closes the problem archive to people in a contest too
    participation = user.profile.current_contest
    if participation is not None and not user.is_superuser:
        contest = participation.contest
        raise ApiProblem(
            403, "in_contest", "Leave the contest to open other problems", contest=contest.key, name=contest.full_name
        )
    problem = Problem.objects.select_related("group").filter(code=code).first()
    if problem is None or not problem.is_accessible_by(user):
        raise ApiProblem(404, "no_problem", "Problem not found")
    return problem


@router.get("/problems/{code}")
def get_problem(request, code: str):
    user = require_authenticated(request)
    problem = find_problem(code, user)
    solved, tried = user_completed_ids(user.profile), user_attempted_ids(user.profile)
    return {
        **serialize_problem_row(problem, solved, tried),
        **serialize_statement(problem, base_url(request)),
        "can_submit": problem.can_submitted_by(user),
        "url": request.build_absolute_uri(problem.get_absolute_url()),
    }


@router.post("/problems/{code}/submit")
def submit_problem(request, code: str, payload: SolutionSchema):
    user = require_authenticated(request)
    problem = find_problem(code, user)
    if not problem.can_submitted_by(user):
        raise ApiProblem(403, "read_only", "You can read this problem but not submit to it")
    submission = submit_solution(user, problem, payload.language, payload.source)
    return {"id": submission.id}


# ------------------------------------------------------------------------------------------------------- submissions


def own_submissions(user):
    return (
        Submission.objects.filter(user=user.profile)
        .select_related("problem", "language", "contest_object")
        .prefetch_related(Prefetch("contest", queryset=ContestSubmission.objects.select_related("problem__contest")))
        .defer("problem__description", "contest_object__description", "error")
        .order_by("-date", "-id")
    )


@router.get("/submissions")
def list_submissions(request, filters: Query[SubmissionFilters]):
    """The person's own submissions, newest first."""
    user = require_authenticated(request)
    queryset = own_submissions(user)
    if filters.problem:
        queryset = queryset.filter(problem__code=filters.problem)
    if filters.contest:
        queryset = queryset.filter(contest_object__key=filters.contest)
    if filters.order is not None:
        queryset = queryset.filter(contest__problem__order=filters.order)
    if filters.result:
        queryset = queryset.filter(result=filters.result)
    page, position = cut_page(queryset, filters)
    return {**position, "items": [serialize_submission_row(submission) for submission in page]}


@router.get("/submissions/{submission_id}")
def get_submission(request, submission_id: int, source: bool = True):
    """Asked again every second or so while the submission is being judged; source=false makes the answer smaller."""
    user = require_authenticated(request)
    submission = (
        Submission.objects.select_related("problem", "language", "user__user", "contest_object", "source")
        .prefetch_related("test_cases")
        .filter(id=submission_id)
        .first()
    )
    if submission is None or not submission.can_see_detail(user):
        raise ApiProblem(404, "no_submission", "Submission not found")
    return serialize_submission(submission, user, with_source=source)


# ---------------------------------------------------------------------------------------------------------- contests


def joined_ids(user):
    return set(
        ContestParticipation.objects.filter(user=user.profile, virtual=ContestParticipation.LIVE).values_list(
            "contest_id", flat=True
        )
    )


@router.get("/contests")
def list_contests(request, filters: Query[ContestFilters]):
    """
    Contests that are open or coming, and one page of those that are over. Contests made for the client are here as
    well: the website hides them.
    """
    user = require_authenticated(request)
    joined = joined_ids(user)
    queryset = Contest.get_visible_contests(user)
    if filters.search.strip():
        queryset = queryset.filter(id__in=search_ids(queryset, filters.search, "key", "name", "topic"))
    present = queryset.filter(end_time__gte=timezone.now()).order_by("start_time", "key")
    past, position = cut_page(queryset.filter(end_time__lt=timezone.now()).order_by("-end_time", "key"), filters)
    return {
        "now": now(),
        "present": [serialize_contest_row(contest, user, joined) for contest in present],
        "past": {**position, "items": [serialize_contest_row(contest, user, joined) for contest in past]},
    }


def find_contest(key, user):
    contest = Contest.objects.filter(key=key).first()
    if contest is None or not (contest.is_in_contest(user) or contest.is_accessible_by(user)):
        raise ApiProblem(404, "no_contest", "Contest not found")
    return contest


def current_participation(contest, user):
    participation = user.profile.current_contest
    return participation if participation is not None and participation.contest_id == contest.id else None


def contest_progress(participation):
    if participation is None:
        return set(), {}
    return contest_completed_ids(participation), contest_attempted_ids(participation)


@router.get("/contests/{key}")
def get_contest(request, key: str):
    user = require_authenticated(request)
    contest = find_contest(key, user)
    participation = current_participation(contest, user)
    description, _ = render_statement(contest.description, contest.markdown_style, base_url(request))
    problems = None
    if contest.can_read_problems(user):
        solved, tried = contest_progress(participation)
        rows = contest.contest_problems.select_related("problem", "contest").defer("problem__description")
        problems = [
            serialize_contest_problem_row(row, participation, user, solved, tried) for row in rows.order_by("order")
        ]
    return {
        "now": now(),
        **serialize_contest_row(contest, user, joined_ids(user)),
        "description": description,
        "participation": serialize_participation(participation),
        "can_join": contest.is_joinable_by(user),
        "problems": problems,
        "ranking": contest.can_see_own_scoreboard(user),
        "full_ranking": contest.can_see_full_scoreboard(user),
        "delayed": contest.delay_contest,
        "fastio": contest.fastio,
        "forbidden_words": contest.forbidden_words.split() if participation is not None else [],
        "url": request.build_absolute_uri(contest.get_absolute_url()),
    }


@router.post("/contests/{key}/join")
def join_contest(request, key: str, payload: JoinSchema = None):
    user = require_authenticated(request)
    contest = find_contest(key, user)
    if not contest.is_joinable_by(user):
        raise ApiProblem(403, "private", "This contest is private")
    participation = enter_contest(contest, user, payload.access_code if payload else None)
    return {"now": now(), "participation": serialize_participation(participation)}


@router.post("/contests/{key}/leave")
def leave_contest(request, key: str):
    exit_contest(key, require_authenticated(request))
    return {"now": now()}


def find_contest_problem(key, order, user):
    contest = find_contest(key, user)
    contest_problem = (
        ContestProblem.objects.select_related("contest", "problem").filter(contest=contest, order=order).first()
    )
    if contest_problem is None:
        raise ApiProblem(404, "no_problem", "Problem not found")
    if not contest.can_read_problems(user):
        raise ApiProblem(403, "join_first", "Join the contest to see its problems")
    participation = current_participation(contest, user)
    if not can_open_contest_problem(contest_problem, participation, user):
        raise ApiProblem(403, "locked", "Solve more problems first", needed=contest_problem.limit_problem)
    return contest_problem, participation


@router.get("/contests/{key}/problems/{order}")
def get_contest_problem(request, key: str, order: int):
    user = require_authenticated(request)
    contest_problem, participation = find_contest_problem(key, order, user)
    contest = contest_problem.contest
    solved, tried = contest_progress(participation)
    return {
        "now": now(),
        **serialize_contest_problem_row(contest_problem, participation, user, solved, tried),
        **serialize_statement(contest_problem.problem, base_url(request), contest),
        "contest": {"key": contest.key, "name": contest.full_name, "exam": contest.is_exam_contest},
        "participation": serialize_participation(participation),
        "can_submit": participation is not None,
        "delayed": contest.delay_contest,
        "fastio": contest.fastio,
        "forbidden_words": contest.forbidden_words.split(),
        "url": request.build_absolute_uri(contest_problem.get_absolute_url()),
    }


@router.post("/contests/{key}/problems/{order}/submit")
def submit_contest_problem(request, key: str, order: int, payload: SolutionSchema):
    user = require_authenticated(request)
    contest_problem, participation = find_contest_problem(key, order, user)
    submission = submit_solution(user, contest_problem.problem, payload.language, payload.source, contest_problem)
    return {"id": submission.id, "submissions_left": submissions_left(contest_problem, participation)}


@router.get("/contests/{key}/ranking")
def get_ranking(request, key: str):
    user = require_authenticated(request)
    contest = find_contest(key, user)
    rows, problems = get_visible_ranking(request, contest, user)
    return {
        "now": now(),
        "full": contest.can_see_full_scoreboard(user),
        "problems": [
            {
                "order": problem.order,
                "label": contest.get_label_for_problem(problem.order),
                "points": problem.points,
            }
            for problem in problems
        ],
        "rows": [
            {**serialize_leaderboard_entry(rank, row), "name": row.participation.user.name or row.username}
            for rank, row in rows
        ],
    }


# ------------------------------------------------------------------------------------------------------------ people


@router.get("/people")
def list_people(request, filters: Query[PeopleFilters]):
    """Everyone by performance points. The rank is the place among all, also in a search."""
    user = require_authenticated(request)
    everyone = Profile.objects.filter(is_unlisted=False, user__is_active=True)
    queryset = everyone.select_related("user").prefetch_related("organizations")
    if filters.search.strip():
        queryset = queryset.filter(id__in=search_ids(everyone, filters.search, "user__username", "name"))
    page, position = cut_page(queryset.order_by("-performance_points", "-problem_count", "user__username"), filters)

    people = list(page)
    ranks = {}
    for points in {person.performance_points for person in people}:
        ranks[points] = everyone.filter(performance_points__gt=points).count() + 1
    return {
        **position,
        "me": user.username,
        "items": [
            {**serialize_profile_summary(person), "place": ranks[person.performance_points]} for person in people
        ],
    }
