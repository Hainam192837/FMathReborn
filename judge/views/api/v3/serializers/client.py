import re

from judge.views.api.v3.serializers.users import serialize_profile_summary
from judge.views.api.v3.services.statements import render_statement
from judge.views.api.v3.services.submissions import (
    can_open_contest_problem,
    get_usable_languages,
    submissions_left,
)
from judge.views.submission import group_test_cases

ANSI_COLOURS = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
# These compare the output with the one right answer, so a computer at home can do the same
PLAIN_CHECKERS = {"", "standard", "identical", "rstripped", "linecount"}


def seconds(duration):
    return duration.total_seconds() if duration is not None else None


def serialize_language(language):
    return {
        "key": language.key,
        "name": language.name,
        "common_name": language.common_name,
        "extension": language.extension,
        "template": language.template,
    }


def serialize_participation(participation):
    if participation is None:
        return None
    contest = participation.contest
    return {
        "key": contest.key,
        "name": contest.full_name,
        "start": participation.start.isoformat(),
        "end": participation.end_time.isoformat(),
        "virtual": participation.virtual,
        "exam": contest.is_exam_contest,
        "can_leave": not contest.forbidden_leave,
    }


def serialize_person(profile):
    return {**serialize_profile_summary(profile), "contest": serialize_participation(profile.current_contest)}


def problem_progress(problem_id, solved, tried):
    """Whether the person has solved the problem, and the points earned so far if not."""
    if problem_id in solved:
        return {"state": "solved", "score": None}
    if problem_id in tried:
        return {"state": "tried", "score": tried[problem_id]["achieved_points"]}
    return {"state": "new", "score": None}


def serialize_problem_row(problem, solved, tried):
    return {
        "code": problem.code,
        "name": problem.name,
        "group": problem.group.full_name if problem.group else None,
        "types": [problem_type.full_name for problem_type in problem.types.all()],
        "points": problem.points,
        "partial": problem.partial,
        "ac_rate": problem.ac_rate,
        "user_count": problem.user_count,
        **problem_progress(problem.id, solved, tried),
    }


def serialize_statement(problem, base_url, contest=None):
    """The part of a problem that is the same inside and outside a contest."""
    page, samples = render_statement(problem.description, problem.markdown_style, base_url)
    limits = {limit.language_id: limit for limit in problem.language_limits.all()}
    languages = []
    for language in get_usable_languages(problem, contest):
        limit = limits.get(language.id)
        languages.append(
            {
                "key": language.key,
                "time_limit": limit.time_limit if limit else problem.time_limit,
                "memory_limit": limit.memory_limit if limit else problem.memory_limit,
            }
        )
    return {
        "time_limit": problem.time_limit,
        "memory_limit": problem.memory_limit,
        "io": problem.io_method,
        "one_answer": getattr(getattr(problem, "data_files", None), "checker", "") in PLAIN_CHECKERS,
        "languages": languages,
        "statement": page,
        "samples": samples,
    }


def serialize_contest_row(contest, user, joined):
    return {
        "key": contest.key,
        "name": contest.full_name,
        "start": contest.start_time.isoformat(),
        "end": contest.end_time.isoformat(),
        "time_limit": seconds(contest.time_limit),
        "open": contest.can_join,
        "user_count": contest.user_count,
        "rated": contest.is_rated,
        "exam": contest.is_exam_contest,
        "needs_code": bool(contest.access_code)
        and not contest.is_editable_by(user)
        and user.profile.id not in contest.editor_ids,
        "joined": contest.id in joined,
    }


def serialize_contest_problem_row(contest_problem, participation, user, solved, tried):
    contest, problem = contest_problem.contest, contest_problem.problem
    is_open = can_open_contest_problem(contest_problem, participation, user)
    return {
        "order": contest_problem.order,
        "label": contest.get_label_for_problem(contest_problem.order),
        # The website does not tell the real name inside a contest either
        "name": contest_problem.temporary_name,
        "points": contest_problem.points,
        "partial": contest_problem.partial,
        "time_limit": problem.time_limit,
        "memory_limit": problem.memory_limit,
        "max_submissions": contest_problem.max_submissions or None,
        "submissions_left": submissions_left(contest_problem, participation),
        "needed": 0 if is_open else contest_problem.limit_problem,
        **problem_progress(problem.id, solved, tried),
    }


def serialize_submission_row(submission):
    contest_submission = submission.contest_or_none
    if contest_submission is not None:
        contest, contest_problem = submission.contest_object, contest_submission.problem
        points, max_points = contest_submission.points, contest_problem.points
        place = {
            "problem": None,
            "name": contest_problem.temporary_name,
            "contest": {"key": contest.key, "name": contest.full_name, "order": contest_problem.order},
        }
    else:
        points, max_points = submission.points, submission.problem.points
        place = {"problem": submission.problem.code, "name": submission.problem.name, "contest": None}
    graded = submission.is_graded
    return {
        "id": submission.id,
        **place,
        "date": submission.date.isoformat(),
        "language": submission.language.key,
        "status": submission.status,
        "result": submission.result,
        "graded": graded,
        # Judged only after the contest ends
        "delayed": not graded and submission.contest_object is not None and submission.contest_object.delay_contest,
        "points": points if graded else None,
        "max_points": max_points,
        "time": submission.time,
        "memory": submission.memory,
    }


def serialize_submission(submission, viewer, with_source=True):
    """One submission with its tests, showing as much of each test as the website does."""
    contest_submission = submission.contest_or_none
    prefix = contest_submission.problem.output_prefix_override if contest_submission is not None else None
    in_contest = viewer.profile.current_contest_id is not None

    grouped, _, _ = group_test_cases(submission.test_cases.all())
    tests, batches = [], []
    for batch in grouped:
        if batch["id"]:
            batches.append({"number": len(batches) + 1, "points": batch["points"], "total": batch["total"]})
        for case in batch["cases"]:
            output = case.output if case.status != "AC" and prefix != 0 else ""
            tests.append(
                {
                    "number": case.case,
                    "batch": len(batches) if batch["id"] else None,
                    "result": case.status,
                    "time": case.time,
                    "memory": case.memory,
                    "points": case.points,
                    "total": case.total,
                    "feedback": case.feedback,
                    "output": output if prefix is None else output[:prefix],
                    "note": "" if in_contest else case.extended_feedback,
                }
            )

    data = {
        **serialize_submission_row(submission),
        "user": submission.user.user.username,
        "pretest": submission.is_pretested,
        # The judge's own failures are for the staff
        "message": ANSI_COLOURS.sub("", submission.error or "") if submission.status != "IE" else "",
        "tests": tests,
        "batches": batches,
    }
    if with_source:
        source = getattr(submission, "source", None)
        data["source"] = source.source if source is not None else ""
    return data
