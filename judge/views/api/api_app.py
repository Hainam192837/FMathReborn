import time
from typing import List, Optional

import jwt
from django.conf import settings
from django.db import IntegrityError
from django.db.models import Max
from django.utils import timezone
from ninja import Router, Schema
from ninja.errors import HttpError
from ninja.security import HttpBearer

from judge.jinja2.markdown import markdown
from judge.models import Contest, ContestParticipation, ContestSubmission
from judge.views.api.auth import get_jwt_secret, get_token_owner, log_in, password_stamp
from judge.views.api.v3.services.submissions import require_open_problem, submit_to_contest

router = Router(tags=["app"])


class ContestListItemSchema(Schema):
    pk: int
    key: str
    name: str
    topic: str
    start_time: str
    end_time: str


class ContestDetailSchema(ContestListItemSchema):
    description: str
    user_count: int


class ContestProblemItemSchema(Schema):
    code: str
    title: str
    order: int
    points: int
    time_limit: float
    memory_limit: int


class ProblemDetailSchema(ContestProblemItemSchema):
    statement: str
    allowed_languages: List[str]
    io_method: dict


class LoginRequestSchema(Schema):
    username: str
    password: str
    code: str = ""


class LoginResponseSchema(Schema):
    access_token: str
    token_type: str
    expires_in: int


def _create_access_token(user, expires_in: int) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user.id),
        "username": user.username,
        "is_staff": user.is_staff,
        "type": "access",
        "pwd": password_stamp(user),
        "iat": now,
        "exp": now + expires_in,
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm="HS256")


class JWTAuth(HttpBearer):
    def authenticate(self, request, token):
        user = get_token_owner(token, "access", get_jwt_secret())
        if user is None:
            raise HttpError(401, "Invalid or expired token")
        # The website does this in ContestMiddleware, which does not know who a token belongs to
        user.profile.update_contest()
        return user


@router.get("/contests/", response=List[ContestListItemSchema], auth=JWTAuth())
def list_contests(request):
    contests = (
        Contest.get_visible_contests(request.auth)
        .filter(is_exam_contest=True)
        .exclude(end_time__lt=timezone.now())
        .order_by("start_time")
    )

    return [
        {
            "pk": contest.pk,
            "key": contest.key,
            "name": contest.name,
            "topic": contest.topic,
            "start_time": contest.start_time.isoformat(),
            "end_time": contest.end_time.isoformat(),
        }
        for contest in contests
    ]


@router.get("/contest/{contest_key}/", response=ContestDetailSchema, auth=JWTAuth())
def get_contest_detail(request, contest_key: str):
    try:
        contest = Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_accessible_by(request.auth):
        raise HttpError(403, "You do not have permission to access this contest")

    return {
        "pk": contest.pk,
        "key": contest.key,
        "name": contest.name,
        "topic": contest.topic,
        "description": contest.description,
        "start_time": contest.start_time.isoformat(),
        "end_time": contest.end_time.isoformat(),
        "user_count": contest.user_count,
    }


@router.get("/contest/{contest_key}/problems/", response=List[ContestProblemItemSchema], auth=JWTAuth())
def list_contest_problems(request, contest_key: str):
    try:
        contest = Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_joinable_by(request.auth):
        raise HttpError(403, "You do not have permission to access this contest")

    if not contest.can_read_problems(request.auth):
        raise HttpError(403, "Join the contest to see its problems")

    contest_problems = (
        contest.contest_problems.select_related("problem").defer("problem__description").order_by("order")
    )

    return [
        {
            "code": contest_problem.problem.code,
            "title": contest_problem.problem.name,
            "order": contest_problem.order,
            "points": int(contest_problem.points),
            "time_limit": contest_problem.problem.time_limit,
            "memory_limit": contest_problem.problem.memory_limit,
        }
        for contest_problem in contest_problems
    ]


@router.get("/contest/{contest_key}/problems/{problem_code}/", response=ProblemDetailSchema, auth=JWTAuth())
def get_contest_problem_detail(request, contest_key: str, problem_code: str):
    try:
        contest = Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_joinable_by(request.auth):
        raise HttpError(403, "You do not have permission to access this contest")

    if not contest.can_read_problems(request.auth):
        raise HttpError(403, "Join the contest to see its problems")

    contest_problem = (
        contest.contest_problems.select_related("problem")
        .prefetch_related("problem__allowed_languages")
        .filter(problem__code=problem_code)
        .first()
    )
    if contest_problem is None:
        raise HttpError(404, "Problem not found in contest")

    require_open_problem(contest_problem, request.auth)
    problem = contest_problem.problem
    rendered_statement = str(markdown(problem.description, problem.markdown_style))

    return {
        "code": problem.code,
        "title": problem.name,
        "order": contest_problem.order,
        "points": int(contest_problem.points),
        "time_limit": problem.time_limit,
        "memory_limit": problem.memory_limit,
        "statement": rendered_statement,
        "allowed_languages": list(problem.allowed_languages.values_list("name", flat=True)),
        "io_method": problem.io_method,
    }


class ContestJoinRequestSchema(Schema):
    access_code: Optional[str] = None


class MessageSchema(Schema):
    detail: str


@router.post("/contest/{contest_key}/join/", response=MessageSchema, auth=JWTAuth())
def join_contest(request, contest_key: str, payload: ContestJoinRequestSchema = None):
    user = request.auth
    profile = user.profile

    try:
        contest = Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_accessible_by(user):
        raise HttpError(403, "You do not have permission to access this contest")

    is_editor = profile.id in contest.editor_ids
    is_tester = profile.id in contest.tester_ids
    can_edit = contest.is_editable_by(user)

    if not contest.can_join and not (is_editor or is_tester):
        raise HttpError(400, "Contest is not currently ongoing")

    if profile.current_contest is not None:
        raise HttpError(400, 'You are already in a contest: "%s"' % profile.current_contest.contest.name)

    if not user.is_superuser and contest.banned_users.filter(id=profile.id).exists():
        raise HttpError(403, "You have been banned from this contest")

    access_code = payload.access_code if payload else None
    requires_access_code = not can_edit and contest.access_code and access_code != contest.access_code

    if contest.ended:
        if requires_access_code:
            raise HttpError(403, "Access code required")

        while True:
            virtual_id = max(
                (
                    ContestParticipation.objects.filter(contest=contest, user=profile).aggregate(
                        virtual_id=Max("virtual")
                    )["virtual_id"]
                    or 0
                )
                + 1,
                1,
            )
            try:
                participation = ContestParticipation.objects.create(
                    contest=contest,
                    user=profile,
                    virtual=virtual_id,
                    real_start=timezone.now(),
                )
            except IntegrityError:
                pass
            else:
                break
    else:
        SPECTATE = ContestParticipation.SPECTATE
        LIVE = ContestParticipation.LIVE
        if not is_editor and requires_access_code:
            raise HttpError(403, "Access code required")
        try:
            participation = ContestParticipation.objects.get(
                contest=contest,
                user=profile,
                virtual=(SPECTATE if is_editor or is_tester else LIVE),
            )
        except ContestParticipation.DoesNotExist:
            if requires_access_code:
                raise HttpError(403, "Access code required")
            participation = ContestParticipation.objects.create(
                contest=contest,
                user=profile,
                virtual=(SPECTATE if is_editor or is_tester else LIVE),
                real_start=timezone.now(),
            )
        else:
            if participation.ended:
                participation = ContestParticipation.objects.get_or_create(
                    contest=contest,
                    user=profile,
                    virtual=SPECTATE,
                    defaults={"real_start": timezone.now()},
                )[0]

    profile.current_contest = participation
    profile.save()
    contest._updating_stats_only = True
    contest.update_user_count()
    return {"detail": "Successfully joined the contest"}


@router.post("/contest/{contest_key}/leave/", response=MessageSchema, auth=JWTAuth())
def leave_contest(request, contest_key: str):
    user = request.auth
    profile = user.profile

    if profile.current_contest is None or profile.current_contest.contest.key != contest_key:
        raise HttpError(400, 'You are not in contest "%s"' % contest_key)

    contest = Contest.objects.get(key=contest_key)
    if contest.forbidden_leave:
        raise HttpError(403, 'You are not allowed to leave contest "%s" at this time' % contest.name)

    profile.remove_contest()
    return {"detail": "Successfully left the contest"}


class CurrentContestSchema(Schema):
    pk: int


class SubmitRequestSchema(Schema):
    language_key: str
    source: str


class SubmitResponseSchema(Schema):
    detail: str
    submission_id: int


class ExistingSubmissionCheckSchema(Schema):
    has_submission: bool
    submission_id: Optional[int] = None
    version_update: Optional[int] = None


class ExistingSubmissionCodeSchema(Schema):
    submission_id: int
    language_key: Optional[str] = None
    source: str


class VersionUpdateSchema(Schema):
    version_update: int


@router.get("/contests/current/", response=Optional[CurrentContestSchema], auth=JWTAuth())
def get_current_contest(request):
    profile = request.auth.profile
    if profile.current_contest is None:
        return None
    participation = profile.current_contest
    contest = participation.contest
    return {
        "pk": contest.pk,
    }


@router.get("/contest/{contest_key}/version/", response=VersionUpdateSchema, auth=JWTAuth())
def check_contest_version(request, contest_key: str):
    try:
        contest = Contest.objects.only("id", "version_update").get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_accessible_by(request.auth):
        raise HttpError(403, "You do not have permission to access this contest")

    return {
        "version_update": contest.version_update,
    }


@router.get(
    "/contest/{contest_key}/problems/{problem_code}/version/",
    response=VersionUpdateSchema,
    auth=JWTAuth(),
)
def check_contest_problem_version(request, contest_key: str, problem_code: str):
    try:
        contest = Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")

    if not contest.is_accessible_by(request.auth):
        raise HttpError(403, "You do not have permission to access this contest")

    contest_problem = (
        contest.contest_problems.select_related("problem")
        .only("problem__version_update")
        .filter(problem__code=problem_code)
        .first()
    )
    if contest_problem is None:
        raise HttpError(404, "Problem not found in contest")

    return {
        "version_update": contest_problem.problem.version_update,
    }


@router.post("/contest/{contest_key}/problems/{problem_code}/submit/", response=SubmitResponseSchema, auth=JWTAuth())
def submit_contest_problem(request, contest_key: str, problem_code: str, payload: SubmitRequestSchema):
    submission, _ = submit_to_contest(request.auth, contest_key, problem_code, payload.language_key, payload.source)
    return {"detail": "Submitted successfully", "submission_id": submission.id}


def _get_current_contest_problem_submission(request, contest_key: str, problem_code: str):
    user = request.auth
    profile = user.profile

    if profile.current_contest is None or profile.current_contest.contest.key != contest_key:
        raise HttpError(403, 'You are not in contest "%s"' % contest_key)

    participation = profile.current_contest
    contest = participation.contest

    contest_problem = contest.contest_problems.select_related("problem").filter(problem__code=problem_code).first()
    if contest_problem is None:
        raise HttpError(404, "Problem not found in contest")

    return (
        ContestSubmission.objects.select_related("submission", "submission__source", "submission__language")
        .filter(participation=participation, problem=contest_problem)
        .first()
    )


@router.get(
    "/contest/{contest_key}/problems/{problem_code}/submission/exists/",
    response=ExistingSubmissionCheckSchema,
    auth=JWTAuth(),
)
def check_existing_contest_submission(request, contest_key: str, problem_code: str):
    existing_cs = _get_current_contest_problem_submission(request, contest_key, problem_code)

    if existing_cs is None:
        return {
            "has_submission": False,
            "submission_id": None,
            "version_update": None,
        }

    submission = existing_cs.submission

    return {
        "has_submission": True,
        "submission_id": submission.id,
        "version_update": submission.version_update,
    }


@router.get(
    "/contest/{contest_key}/problems/{problem_code}/submission/source/",
    response=ExistingSubmissionCodeSchema,
    auth=JWTAuth(),
)
def get_existing_contest_submission_source(request, contest_key: str, problem_code: str):
    existing_cs = _get_current_contest_problem_submission(request, contest_key, problem_code)

    if existing_cs is None:
        raise HttpError(404, "Submission not found")

    submission = existing_cs.submission
    source_obj = getattr(submission, "source", None)

    return {
        "submission_id": submission.id,
        "language_key": submission.language.key if submission.language_id else None,
        "source": source_obj.source if source_obj is not None else "",
    }


@router.post("/auth/login/", response=LoginResponseSchema, auth=None)
def login(request, payload: LoginRequestSchema):
    user = log_in(request, payload)

    expires_in = int(getattr(settings, "DMOJ_API_JWT_EXP_SECONDS", 1800))
    access_token = _create_access_token(user, expires_in=expires_in)
    return {
        "access_token": access_token,
        "token_type": "Bearer",
        "expires_in": expires_in,
    }
