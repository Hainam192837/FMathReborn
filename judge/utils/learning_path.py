"""The learning path: the problems of each stage, how far somebody has got, and what comes next."""

from collections import defaultdict
from dataclasses import dataclass, field

from django.db.models import Count

from judge.models import PathStage, Problem, Submission
from judge.utils.problems import user_attempted_ids, user_completed_ids


@dataclass
class PathProblem:
    id: int
    code: str
    name: str
    points: float
    level: str
    is_solved: bool
    is_tried: bool


@dataclass
class StageProgress:
    number: int
    stage: PathStage
    problems: list = field(default_factory=list)

    @property
    def solved(self):
        return sum(problem.is_solved for problem in self.problems)

    @property
    def is_done(self):
        return self.solved == len(self.problems)


def get_path(profile=None, with_hidden=False):
    """All stages in their order, each with its problems from few points to many."""
    stages = PathStage.objects.all() if with_hidden else PathStage.objects.filter(visible=True)
    path = [StageProgress(number, stage) for number, stage in enumerate(stages, 1)]
    solved = user_completed_ids(profile) if profile is not None else ()
    tried = user_attempted_ids(profile) if profile is not None else ()

    problems = defaultdict(list)
    rows = (
        PathStage.problems.through.objects.filter(problem__is_public=True, problem__is_organization_private=False)
        .order_by("problem__points", "problem__code")
        .values_list(
            "pathstage_id",
            "problem_id",
            "problem__code",
            "problem__name",
            "problem__points",
            "problem__group__full_name",
        )
    )
    for stage_id, id, code, name, points, level in rows:
        problems[stage_id].append(PathProblem(id, code, name, points, level or "", id in solved, id in tried))
    for progress in path:
        progress.problems = problems[progress.stage.id]
    return path


def get_next(path, last_id=None):
    """
    Where to go on after the problem somebody worked on last: that problem itself if it is not solved, then the rest of
    its stage, the stages behind it, and at the end what was left out before. None when everything is solved.
    """
    here = next((place for place, step in enumerate(path) if any(p.id == last_id for p in step.problems)), None)
    if here is None:
        steps, ids = path, []
    else:
        steps = path[here:] + path[:here]
        ids = [problem.id for problem in path[here].problems]
    for step in steps:
        problems = step.problems
        if here is not None and step is path[here]:
            place = ids.index(last_id)
            problems = problems[place:] + problems[:place]
        for problem in problems:
            if not problem.is_solved:
                return step, problem
    return None


def get_last_problem_id(profile, path):
    """The problem of the path that this person submitted to last."""
    ids = [problem.id for step in path for problem in step.problems]
    return (
        Submission.objects.filter(user=profile, problem_id__in=ids)
        .order_by("-id")
        .values_list("problem_id", flat=True)
        .first()
    )


def get_similar_problem(problem, profile):
    """An unsolved problem with the same topic that is just as hard or a little harder."""
    return (
        Problem.objects.filter(
            is_public=True, is_organization_private=False, points__gte=problem.points, types__in=problem.types.all()
        )
        .exclude(id__in=user_completed_ids(profile) | {problem.id})
        .annotate(shared=Count("types"))
        .order_by("points", "-shared", "code")
        .first()
    )
