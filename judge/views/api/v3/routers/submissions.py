
from django.http import JsonResponse
from ninja import Field, Query, Router, Schema
from ninja.errors import HttpError

from judge.models import ContestSubmission, Problem, Submission
from judge.views.api.v3.permissions import require_authenticated
from judge.views.api.v3.schemas.submission import (
    ContestSubmissionItemSchema,
    ContestSubmissionSourceSchema,
    SubmissionDetailSchema,
    SubmissionListItemSchema,
    SubmitRequestSchema,
    SubmitResponseSchema,
)
from judge.views.api.v3.serializers.submissions import (
    serialize_contest_submission,
    serialize_contest_submission_source,
    serialize_submission_detail,
    serialize_submission_list_item,
)
from judge.views.api.v3.services.contests import get_contest_problem_or_404, get_current_participation_or_403
from judge.views.api.v3.services.submissions import submit_to_contest

router = Router(tags=["submissions"])


class SubmissionListFilters(Schema):
    user: str | None = None
    problem: str | None = None
    result: str | None = None
    page: int = 1
    page_size: int = Field(20, ge=1, le=100)


@router.get("/submissions", response=list[SubmissionListItemSchema])
def list_submissions(request, filters: Query[SubmissionListFilters]):
    user = require_authenticated(request)
    queryset = Submission.objects.select_related("problem", "user__user", "language").order_by("-id")
    queryset = queryset.filter(problem__in=Problem.get_visible_problems(user).values("id"))

    if filters.user:
        queryset = queryset.filter(user__user__username=filters.user)
    if filters.problem:
        queryset = queryset.filter(problem__code=filters.problem)
    if filters.result:
        queryset = queryset.filter(result=filters.result)

    start = max(filters.page - 1, 0) * filters.page_size
    end = start + filters.page_size
    data = [serialize_submission_list_item(submission) for submission in queryset[start:end]]
    response = JsonResponse(data, safe=False)
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


@router.get("/submissions/{submission_id}", response=SubmissionDetailSchema)
def get_submission(request, submission_id: int):
    user = require_authenticated(request)
    try:
        submission = Submission.objects.select_related("problem", "user__user", "language").prefetch_related(
            "test_cases"
        ).get(id=submission_id)
    except Submission.DoesNotExist:
        raise HttpError(404, "Submission not found")

    if not submission.can_see_detail(user):
        raise HttpError(403, "Permission denied")

    data = serialize_submission_detail(submission)
    response = JsonResponse(data)
    response["Cache-Control"] = "no-store, no-cache, must-revalidate, private"
    response["Pragma"] = "no-cache"
    response["Expires"] = "0"
    return response


@router.post(
    "/contests/{contest_key}/problems/{problem_code}/submit",
    response=SubmitResponseSchema,
)
def submit_contest_problem(request, contest_key: str, problem_code: str, payload: SubmitRequestSchema):
    submission, replaced_existing = submit_to_contest(
        require_authenticated(request), contest_key, problem_code, payload.language_key, payload.source
    )
    return {
        "detail": "Submitted successfully",
        "submission_id": submission.id,
        "replaced_existing": replaced_existing,
    }


@router.get(
    "/contests/{contest_key}/problems/{problem_code}/submissions",
    response=list[ContestSubmissionItemSchema],
)
def list_contest_problem_submissions(request, contest_key: str, problem_code: str):
    participation = get_current_participation_or_403(require_authenticated(request), contest_key)
    contest_problem = get_contest_problem_or_404(participation.contest, problem_code)

    submissions = (
        Submission.objects.filter(contest__participation=participation, contest__problem=contest_problem)
        .select_related("language", "source")
        .order_by("-date")
    )
    return [serialize_contest_submission(submission, include_source=True) for submission in submissions]


@router.get(
    "/contests/{contest_key}/problems/{problem_code}/submission/{contest_submission_id}",
    response=ContestSubmissionSourceSchema,
)
def get_contest_problem_submission_source(
    request,
    contest_key: str,
    problem_code: str,
    contest_submission_id: int,
):
    participation = get_current_participation_or_403(require_authenticated(request), contest_key)
    contest_problem = get_contest_problem_or_404(participation.contest, problem_code)

    contest_submission = (
        ContestSubmission.objects.select_related("submission", "submission__source", "submission__language")
        .filter(
            id=contest_submission_id,
            participation=participation,
            problem=contest_problem,
        )
        .first()
    )
    if contest_submission is None:
        raise HttpError(404, "Contest submission not found")

    return serialize_contest_submission_source(contest_submission)
