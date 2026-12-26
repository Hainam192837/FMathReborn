from ninja import Field, Query, Router, Schema
from ninja.errors import HttpError

from judge.jinja2.markdown import markdown
from judge.models import Contest, ContestSubmission
from judge.views.api.v3.cache import etag_json_response, etag_not_modified_response
from judge.views.api.v3.permissions import require_authenticated
from judge.views.api.v3.schemas.auth import MessageSchema
from judge.views.api.v3.schemas.contest import (
    ContestDetailSchema,
    ContestJoinRequestSchema,
    ContestListItemSchema,
    ContestProblemSchema,
    LeaderboardEntrySchema,
)
from judge.views.api.v3.schemas.problem import ContestProblemDetailSchema
from judge.views.api.v3.serializers.contests import (
    serialize_contest_detail,
    serialize_contest_list_item,
    serialize_contest_problem,
    serialize_leaderboard_entry,
)
from judge.views.api.v3.services.contests import (
    enter_contest,
    exit_contest,
    get_contest_or_404,
    get_contest_problem_or_404,
    get_visible_ranking,
    require_contest_access,
    require_contest_problems,
)
from judge.views.api.v3.services.submissions import require_open_problem

router = Router(tags=["contests"])


class ContestListFilters(Schema):
    tag: str | None = None
    page: int = 1
    page_size: int = Field(20, ge=1, le=100)


@router.get("/contests", response=list[ContestListItemSchema])
def list_contests(request, filters: Query[ContestListFilters]):
    user = require_authenticated(request)
    tag_filter = filters.tag or ""
    etag_key = f"api:v3:contests:list:user:{user.id}:tag:{tag_filter}:page:{filters.page}:size:{filters.page_size}"
    not_modified = etag_not_modified_response(request, etag_key=etag_key)
    if not_modified is not None:
        return not_modified

    queryset = Contest.get_visible_contests(user).prefetch_related("tags").order_by("-end_time")
    if filters.tag:
        queryset = queryset.filter(tags__name=filters.tag)

    start = max(filters.page - 1, 0) * filters.page_size
    end = start + filters.page_size
    data = [serialize_contest_list_item(contest, user) for contest in queryset[start:end]]
    return etag_json_response(request, data, etag_key=etag_key, safe=False)


@router.get("/contests/{contest_key}", response=ContestDetailSchema)
def get_contest(request, contest_key: str):
    user = require_authenticated(request)
    etag_key = f"api:v3:contests:{contest_key}:user:{user.id}"
    not_modified = etag_not_modified_response(request, etag_key=etag_key)
    if not_modified is not None:
        return not_modified

    contest = get_contest_or_404(contest_key)

    if not contest.is_accessible_by(user):
        raise HttpError(404, "Contest not found")

    return etag_json_response(request, serialize_contest_detail(contest, user), etag_key=etag_key)


@router.post("/contests/{contest_key}/join", response=MessageSchema)
def join_contest(request, contest_key: str, payload: ContestJoinRequestSchema = None):
    user = require_authenticated(request)
    contest = require_contest_access(get_contest_or_404(contest_key), user)
    enter_contest(contest, user, payload.access_code if payload else None)
    return {"detail": "Successfully joined the contest"}


@router.post("/contests/{contest_key}/leave", response=MessageSchema)
def leave_contest(request, contest_key: str):
    user = require_authenticated(request)
    exit_contest(contest_key, user)
    return {"detail": "Successfully left the contest"}


@router.get("/contests/{contest_key}/problems", response=list[ContestProblemSchema])
def list_contest_problems(request, contest_key: str):
    user = require_authenticated(request)
    etag_key = f"api:v3:contests:{contest_key}:problems:user:{user.id}"
    not_modified = etag_not_modified_response(request, etag_key=etag_key)
    if not_modified is not None:
        return not_modified

    contest = require_contest_problems(get_contest_or_404(contest_key), user)
    contest_problems = contest.contest_problems.select_related("problem").order_by("order")
    data = [serialize_contest_problem(contest, contest_problem) for contest_problem in contest_problems]
    return etag_json_response(request, data, etag_key=etag_key, safe=False)


@router.get("/contests/{contest_key}/leaderboard", response=list[LeaderboardEntrySchema])
def get_contest_leaderboard(request, contest_key: str):
    user = require_authenticated(request)
    contest = require_contest_access(get_contest_or_404(contest_key), user)
    ranking_rows, _ = get_visible_ranking(request, contest, user)
    return [serialize_leaderboard_entry(rank, entry) for rank, entry in ranking_rows]


@router.get("/contests/{contest_key}/problems/{problem_code}", response=ContestProblemDetailSchema)
def get_contest_problem_detail(request, contest_key: str, problem_code: str):
    user = require_authenticated(request)
    etag_key = f"api:v3:contests:{contest_key}:problems:{problem_code}:user:{user.id}"
    not_modified = etag_not_modified_response(request, etag_key=etag_key)
    if not_modified is not None:
        return not_modified

    contest = require_contest_problems(get_contest_or_404(contest_key), user)
    contest_problem = get_contest_problem_or_404(contest, problem_code, with_languages=True)
    require_open_problem(contest_problem, user)
    problem = contest_problem.problem

    participation = user.profile.current_contest
    latest_submission = None
    if participation is not None and participation.contest_id == contest.id:
        latest_submission = (
            ContestSubmission.objects.select_related("submission")
            .filter(participation=participation, problem=contest_problem)
            .first()
        )

    data = {
        **serialize_contest_problem(contest, contest_problem),
        "statement": str(markdown(problem.description, problem.markdown_style)),
        "allowed_languages": list(problem.allowed_languages.values_list("key", flat=True)),
        "io_method": problem.io_method,
        "version_update": problem.version_update,
        "has_submission": latest_submission is not None,
        "latest_submission_id": latest_submission.submission_id if latest_submission is not None else None,
        "latest_submission_version": (
            latest_submission.submission.version_update if latest_submission is not None else None
        ),
    }
    return etag_json_response(request, data, etag_key=etag_key)
