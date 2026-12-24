from functools import partial

from django.db import IntegrityError
from django.db.models import Max
from django.utils import timezone
from ninja.errors import HttpError

from judge.models import Contest, ContestParticipation
from judge.views.api.v3.errors import ApiProblem
from judge.views.contest.ranking import base_contest_ranking_list, get_contest_ranking_list


def get_contest_or_404(contest_key: str) -> Contest:
    try:
        return Contest.objects.get(key=contest_key)
    except Contest.DoesNotExist:
        raise HttpError(404, "Contest not found")


def require_contest_access(contest: Contest, user) -> Contest:
    if not contest.is_accessible_by(user):
        raise HttpError(403, "You do not have permission to access this contest")
    return contest


def require_contest_joinable(contest: Contest, user) -> Contest:
    if not contest.is_joinable_by(user):
        raise HttpError(403, "You do not have permission to access this contest")
    return contest


def require_contest_problems(contest: Contest, user) -> Contest:
    require_contest_joinable(contest, user)
    if not contest.can_read_problems(user):
        raise ApiProblem(403, "join_first", "Join the contest to see its problems")
    return contest


def get_contest_problem_or_404(contest: Contest, problem_code: str, with_languages: bool = False):
    queryset = contest.contest_problems.select_related("problem")
    if with_languages:
        queryset = queryset.prefetch_related("problem__allowed_languages")

    contest_problem = queryset.filter(problem__code=problem_code).first()
    if contest_problem is None:
        raise HttpError(404, "Problem not found in contest")
    return contest_problem


def enter_contest(contest: Contest, user, access_code=None) -> ContestParticipation:
    """Put the person into the contest, with the same rules as the website's join button."""
    profile = user.profile
    is_editor = profile.id in contest.editor_ids
    is_tester = profile.id in contest.tester_ids
    can_edit = contest.is_editable_by(user)

    if not contest.can_join and not (is_editor or is_tester):
        raise ApiProblem(400, "not_open", "Contest is not currently ongoing")

    if profile.current_contest is not None:
        current = profile.current_contest.contest
        raise ApiProblem(
            400,
            "in_other_contest",
            'You are already in a contest: "%s"' % current.name,
            contest=current.key,
            name=current.name,
        )

    if not user.is_superuser and contest.banned_users.filter(id=profile.id).exists():
        raise ApiProblem(403, "banned", "You have been banned from this contest")

    requires_access_code = not can_edit and contest.access_code and access_code != contest.access_code

    if contest.ended:
        if requires_access_code:
            raise ApiProblem(403, "access_code", "Access code required")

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
                continue
            break
    else:
        spectate = ContestParticipation.SPECTATE
        live = ContestParticipation.LIVE
        if not is_editor and requires_access_code:
            raise ApiProblem(403, "access_code", "Access code required")
        try:
            participation = ContestParticipation.objects.get(
                contest=contest,
                user=profile,
                virtual=(spectate if is_editor or is_tester else live),
            )
        except ContestParticipation.DoesNotExist:
            if requires_access_code:
                raise ApiProblem(403, "access_code", "Access code required")
            participation = ContestParticipation.objects.create(
                contest=contest,
                user=profile,
                virtual=(spectate if is_editor or is_tester else live),
                real_start=timezone.now(),
            )
        else:
            if participation.ended:
                participation = ContestParticipation.objects.get_or_create(
                    contest=contest,
                    user=profile,
                    virtual=spectate,
                    defaults={"real_start": timezone.now()},
                )[0]

    profile.current_contest = participation
    profile.save(update_fields=["current_contest"])
    contest._updating_stats_only = True
    contest.update_user_count()
    return participation


def exit_contest(contest_key: str, user):
    current = user.profile.current_contest
    if current is None or current.contest.key != contest_key:
        raise ApiProblem(400, "not_in_contest", 'You are not in contest "%s"' % contest_key)
    if current.contest.forbidden_leave:
        raise ApiProblem(
            403, "forbidden_leave", 'You are not allowed to leave contest "%s" at this time' % current.contest.name
        )
    user.profile.remove_contest()


def get_visible_ranking(request, contest: Contest, user):
    """The scoreboard as this person may see it: everybody, or only their own row while it is hidden."""
    if not contest.can_see_own_scoreboard(user):
        raise ApiProblem(403, "ranking_hidden", "You do not have permission to view this leaderboard")
    if contest.can_see_full_scoreboard(user):
        return get_contest_ranking_list(request, contest)

    own_row = contest.users.filter(user=user.profile, virtual=ContestParticipation.LIVE)
    return get_contest_ranking_list(
        request,
        contest,
        ranking_list=partial(base_contest_ranking_list, queryset=own_row),
        ranker=lambda rows, key: (("???", row) for row in rows),
    )


def get_current_participation_or_403(user, contest_key: str):
    profile = user.profile
    if profile.current_contest is None or profile.current_contest.contest.key != contest_key:
        raise ApiProblem(403, "not_in_contest", 'You are not in contest "%s"' % contest_key)
    return profile.current_contest
