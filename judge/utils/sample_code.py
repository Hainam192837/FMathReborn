"""The sample code of an editorial stays closed until the reader has worked on the problem."""

from dataclasses import dataclass
from typing import Optional

from django.conf import settings

from judge.models import Homework, Submission
from judge.utils.problems import user_completed_ids

# Only a program that ran and was wrong counts as a try
WRONG = ("WA", "TLE", "MLE", "OLE", "RTE", "IR")


@dataclass
class CodeLock:
    """Why the code is still closed. In homework and in a contest only a solution of one's own opens it."""

    needs_login: bool = False
    in_contest: bool = False
    homework: Optional[Homework] = None
    tries: int = 0
    tries_needed: int = settings.TMATH_SAMPLE_CODE_TRIES


def get_code_lock(solution, user, profile):
    """None for those who may see the code: whoever solved the problem or tried hard enough, setters and teachers."""
    problem = solution.problem
    if profile is None:
        return CodeLock(needs_login=True)
    if (
        problem.id in user_completed_ids(profile)
        or problem.is_editable_by(user)
        or user.has_perm("judge.see_private_solution")
        or solution.authors.filter(id=profile.id).exists()
        or profile.admin_of.exists()
    ):
        return None
    if problem.is_in_running_contest():
        return CodeLock(in_contest=True)
    homework = Homework.objects.open_for(profile).filter(problems=problem).select_related("organization").first()
    if homework is not None:
        return CodeLock(homework=homework)
    tries = Submission.objects.filter(user=profile, problem=problem, status="D", result__in=WRONG).count()
    return None if tries >= settings.TMATH_SAMPLE_CODE_TRIES else CodeLock(tries=tries)
