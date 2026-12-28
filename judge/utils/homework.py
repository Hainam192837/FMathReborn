"""Who has solved which problem of a homework, and whether it was in time."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from django.db.models import F, Max, Min, Q
from unidecode import unidecode

from judge.models import Homework, Problem, Submission

SOLVED = Q(result="AC", points=F("problem__points"))


@dataclass
class Result:
    """What one person has done for one problem."""

    state: str = ""  # "solved", "late", "tried", or nothing at all
    solved_on: Optional[datetime] = None
    # Out of 100, the best submission before the deadline
    percent: int = 0


def get_problems(homework):
    return homework.problems.select_related("group").order_by("points", "code")


def get_open_problems(organization):
    """The problems that every member of the organization can open, so the ones that may become homework."""
    return Problem.objects.filter(
        Q(is_organization_private=False) | Q(organizations=organization), is_public=True
    ).distinct()


def get_students(organization):
    """The members without the teachers, by their given names, which come last in Vietnamese."""

    def by_name(profile):
        name = unidecode(profile.name or profile.user.username).lower().split()
        return name[-1:], name

    members = organization.members.exclude(admin_of=organization).select_related("user")
    return sorted(members.defer("about", "user_script", "notes"), key=by_name)


def get_solved_times(profiles, problem_ids):
    """{(profile id, problem id): when it was solved for the first time}"""
    rows = (
        Submission.objects.filter(SOLVED, user__in=profiles, problem__in=problem_ids)
        .order_by()
        .values_list("user_id", "problem_id")
        .annotate(solved_on=Min("date"))
    )
    return {(user_id, problem_id): solved_on for user_id, problem_id, solved_on in rows}


def get_results(homework, profiles):
    """{(profile id, problem id): Result} of everybody who has submitted anything."""
    rows = (
        Submission.objects.filter(user__in=profiles, problem__in=homework.problems.all())
        .order_by()
        .values_list("user_id", "problem_id", "problem__points")
        .annotate(solved_on=Min("date", filter=SOLVED), best=Max("points", filter=Q(date__lte=homework.deadline)))
    )
    results = {}
    for user_id, problem_id, points, solved_on, best in rows:
        state = "tried" if solved_on is None else "solved" if solved_on <= homework.deadline else "late"
        # Rounded down: 100 is only for a complete solution
        percent = int(100 * (best or 0) / points) if points else 0
        results[user_id, problem_id] = Result(state, solved_on, 100 if state == "solved" else min(percent, 99))
    return results


@dataclass
class Overview:
    """A homework in a list, with how far one person is or, for the teacher, how many are through."""

    homework: Homework
    problem_ids: list
    solved: int = 0
    students: int = 0
    finished: int = 0


def get_overviews(all_homework, profile=None, students=()):
    problems = {homework.id: [] for homework in all_homework}
    rows = Homework.problems.through.objects.filter(homework__in=all_homework)
    for homework_id, problem_id in rows.values_list("homework_id", "problem_id"):
        problems[homework_id].append(problem_id)
    people = ([profile] if profile is not None else []) + list(students)
    solved = get_solved_times(people, {id for ids in problems.values() for id in ids}) if people else {}
    return [
        Overview(
            homework=homework,
            problem_ids=ids,
            solved=sum((profile.id, id) in solved for id in ids) if profile is not None else 0,
            students=len(students),
            finished=sum(all((student.id, id) in solved for id in ids) for student in students) if ids else 0,
        )
        for homework, ids in ((homework, problems[homework.id]) for homework in all_homework)
    ]
