"""Submitting from a program, with the same checks as the submit pages of the website."""

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from judge.models import ContestProblem, ContestSubmission, Submission, SubmissionSource
from judge.views.api.v3.errors import ApiProblem


def get_usable_languages(problem, contest=None):
    """The languages this problem can be judged in right now."""
    languages = problem.usable_languages.filter(file_only=False)
    if contest is not None and contest.is_limit_language and contest.limit_language_id:
        languages = languages.filter(id=contest.limit_language_id)
    return languages.order_by("name", "key")


def count_contest_submissions(contest_problem, participation):
    # A submission the judge failed on does not use up an attempt, as on the website
    return (
        ContestSubmission.objects.filter(participation=participation, problem=contest_problem)
        .exclude(submission__status="IE")
        .count()
    )


def submissions_left(contest_problem, participation):
    """None means there is no limit. On the website a limit of 0 is none either."""
    if not contest_problem.max_submissions or participation is None:
        return None
    return max(0, contest_problem.max_submissions - count_contest_submissions(contest_problem, participation))


def can_open_contest_problem(contest_problem, participation, user):
    """Some problems open only after enough others are solved."""
    if participation is None or participation.virtual >= 1 or contest_problem.contest.is_editable_by(user):
        return True
    return contest_problem.is_enough_problem(participation)


def require_open_problem(contest_problem, user):
    """For everything that hands out a statement. Call it after can_read_problems()."""
    participation = user.profile.current_contest
    if participation is not None and participation.contest_id != contest_problem.contest_id:
        participation = None
    if not can_open_contest_problem(contest_problem, participation, user):
        raise ApiProblem(403, "locked", "Solve more problems first", needed=contest_problem.limit_problem)


def _check_source(source, language, contest):
    if not source.strip():
        raise ApiProblem(400, "empty_source", "The source code is empty")
    if len(source) > settings.MAX_LEN_SOURCE:
        raise ApiProblem(400, "source_too_long", "The source code is too long", limit=settings.MAX_LEN_SOURCE)
    if contest is None:
        return
    if contest.fastio and language.common_name == "C++" and "sync_with_stdio(" not in source:
        raise ApiProblem(400, "fastio", "This contest requires fast I/O: add ios::sync_with_stdio(false)")
    for word in contest.forbidden_words.split():
        if word in source:
            raise ApiProblem(400, "forbidden_word", 'The source code contains a forbidden word: "%s"' % word, word=word)


def _check_queue(user):
    waiting = (
        Submission.objects.filter(user=user.profile, rejudged_date__isnull=True)
        .exclude(contest_object__isnull=False, contest_object__delay_contest=True)
        .exclude(status__in=["D", "IE", "CE", "AB"])
        .count()
    )
    if waiting >= settings.DMOJ_SUBMISSION_LIMIT and not user.has_perm("judge.spam_submission"):
        raise ApiProblem(429, "queue_full", "Your previous submissions are still being judged")


def submit_to_contest(user, contest_key, problem_code, language_key, source):
    """
    For the older addresses of the API, which name the contest and the problem. Returns the submission and whether it
    took the place of an earlier one.
    """
    participation = user.profile.current_contest
    if participation is None or participation.contest.key != contest_key:
        raise ApiProblem(403, "not_in_contest", 'You are not in contest "%s"' % contest_key)
    contest_problem = (
        participation.contest.contest_problems.select_related("contest", "problem")
        .filter(problem__code=problem_code)
        .first()
    )
    if contest_problem is None:
        raise ApiProblem(404, "no_such_problem", "Problem not found in contest")
    earlier = set(
        ContestSubmission.objects.filter(participation=participation, problem=contest_problem).values_list(
            "submission_id", flat=True
        )
    )
    submission = submit_solution(user, contest_problem.problem, language_key, source, contest_problem)
    return submission, submission.id in earlier


def submit_solution(user, problem, language_key, source, contest_problem=None):
    """
    Create a submission and send it to the judges. A problem of the contest the person is in counts for the contest,
    even when it was opened from the problem list, as on the website.
    """
    profile = user.profile
    participation = profile.current_contest
    if contest_problem is None and participation is not None:
        contest_problem = ContestProblem.objects.filter(contest=participation.contest_id, problem=problem).first()
    contest = contest_problem.contest if contest_problem is not None else None

    if contest is not None and (participation is None or participation.contest_id != contest.id):
        raise ApiProblem(403, "not_in_contest", "Join the contest before submitting")
    if participation is not None and participation.contest.start_time > timezone.now():
        raise ApiProblem(403, "not_started", "The contest has not started yet")
    if contest is not None:
        require_open_problem(contest_problem, user)

    language = get_usable_languages(problem, contest).filter(key=language_key).first()
    if language is None:
        raise ApiProblem(400, "language", "This problem cannot be judged in that language now", language=language_key)
    _check_source(source, language, contest)
    if not user.is_superuser and problem.banned_users.filter(id=profile.id).exists():
        raise ApiProblem(403, "banned", "You are not allowed to submit to this problem")
    _check_queue(user)

    # In a contest made for the client only the last solution of each problem counts, so it takes the old one's place
    previous = None
    if contest is not None and contest.is_exam_contest:
        previous = Submission.objects.filter(
            contest__participation=participation, contest__problem=contest_problem
        ).first()
        if previous is not None and previous.status in ("P", "G"):
            raise ApiProblem(429, "queue_full", "Your previous submissions are still being judged")
    if contest is not None and submissions_left(contest_problem, participation) == 0:
        raise ApiProblem(403, "no_submissions_left", "You have used all submissions for this problem")

    with transaction.atomic():
        if previous is not None:
            submission = previous
            submission.language = language
            submission.date = timezone.now()
            submission.status = "QU"
            submission.result = submission.error = submission.time = submission.memory = submission.points = None
            submission.case_points = submission.case_total = submission.current_testcase = 0
            submission.rejudged_date = None
            submission.save()
            submission.test_cases.all().delete()
            SubmissionSource.objects.update_or_create(submission=submission, defaults={"source": source})
        else:
            submission = Submission(user=profile, problem=problem, language=language, contest_object=contest)
            if contest is not None and participation.live:
                submission.locked_after = contest.locked_after
            submission.save()
            submission.source = SubmissionSource.objects.create(submission=submission, source=source)
            if contest is not None:
                ContestSubmission.objects.create(
                    submission=submission, problem=contest_problem, participation=participation
                )

    if contest is None or not contest.delay_contest:
        submission.judge(force_judge=True)
    return submission
