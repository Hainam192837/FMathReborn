from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.http import Http404, HttpResponse, HttpResponseBadRequest, HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from judge.highlight_code import highlight_code
from judge.models import Log, Solution, Submission
from judge.utils.failed_test import get_failed_test
from judge.utils.learning_path import get_next, get_path, get_similar_problem
from judge.utils.problem_data import get_numbered_tests, open_archive, read_test

from .base import SubmissionDetailBase
from .testcases import combine_statuses, group_test_cases


class SubmissionSource(SubmissionDetailBase):
    template_name = "submission/source.html"

    def get_queryset(self):
        return super().get_queryset().select_related("source")

    def get_context_data(self, **kwargs):
        context = super(SubmissionSource, self).get_context_data(**kwargs)
        submission = self.object
        Log.objects.create(
            user=self.request.user.profile,
            title="View source code",
            message='View source code of submission\'s problem "%s"' % (submission.problem),
            object_id=submission.pk,
            object_title=submission,
        )
        context["raw_source"] = submission.source.source.rstrip("\n")
        context["highlighted_source"] = highlight_code(submission.source.source, submission.language.pygments)
        return context


def read_failed_tests(submission, cases):
    """{number: {"input": text, "answer": text}} of all tests that failed, for those who may see the whole test data."""
    failed = {case.case for case in cases if case.status not in ("AC", "SC")}
    if not failed or submission.is_pretested:
        return {}
    tests = get_numbered_tests(submission.problem)
    result = {}
    with open_archive(submission.problem) as archive:
        if archive is not None:
            for number in failed & tests.keys():
                texts = read_test(archive, tests[number])
                if texts is not None:
                    input, answer, is_whole = texts
                    end = "" if is_whole else "..."
                    result[number] = {"input": input + end, "answer": answer + end}
    return result


def get_next_step(submission, user, profile):
    """What to do after this result: the next problem for whoever solved this one, the editorial for whoever did not."""
    problem = submission.problem
    editorial = Solution.objects.filter(problem=problem).first()
    if editorial is not None and (problem.is_in_running_contest() or not editorial.is_accessible_by(user)):
        editorial = None
    stage = following = None
    if submission.result == "AC" and submission.points >= problem.points:
        path = get_path(profile)
        in_path = [own for step in path for own in step.problems if own.id == problem.id]
        for own in in_path:
            # The list of solved problems may be a moment older than this result
            own.is_solved = True
        if in_path:
            stage, following = get_next(path, problem.id) or (None, None)
        if following is None:
            following = get_similar_problem(problem, profile)
    return {"editorial": editorial, "stage": stage, "problem": following}


@method_decorator(never_cache, name="dispatch")
class SubmissionStatus(SubmissionDetailBase):
    template_name = "submission/status.html"

    def get_context_data(self, **kwargs):
        context = super(SubmissionStatus, self).get_context_data(**kwargs)
        submission = self.object
        user = self.request.user
        cases = list(submission.test_cases.all())

        context["batches"], statuses, context["max_execution_time"] = group_test_cases(cases)
        context["statuses"] = combine_statuses(statuses, submission)
        context["cases_data"] = {}
        context["failed_test"] = None
        if submission.is_graded and submission.status == "D":
            if submission.problem.is_testcase_accessible_by(user):
                context["cases_data"] = read_failed_tests(submission, cases)
            context["may_see_failed_test"] = submission.problem.is_failed_test_accessible_by(user)
            if context["may_see_failed_test"]:
                context["failed_test"] = get_failed_test(submission, cases)
            if submission.user_id == self.request.profile.id and not self.request.in_contest:
                context["next_step"] = get_next_step(submission, user, self.request.profile)

        context["time_limit"] = submission.problem.time_limit
        try:
            lang_limit = submission.problem.language_limits.get(language=submission.language)
        except ObjectDoesNotExist:
            pass
        else:
            context["time_limit"] = lang_limit.time_limit
        return context


@method_decorator(never_cache, name="dispatch")
class SubmissionTestCaseQuery(SubmissionStatus):
    template_name = "submission/status-testcases.html"

    def get(self, request, *args, **kwargs):
        if "id" not in request.GET or not request.GET["id"].isdigit():
            return HttpResponseBadRequest()
        self.kwargs[self.pk_url_kwarg] = kwargs[self.pk_url_kwarg] = int(request.GET["id"])
        return super(SubmissionTestCaseQuery, self).get(request, *args, **kwargs)


class SubmissionSourceRaw(SubmissionSource):
    def get(self, request, *args, **kwargs):
        if not (self.request.user.is_authenticated and (self.request.user.is_superuser or self.request.user.is_staff)):
            raise Http404()
        submission = self.get_object()
        return HttpResponse(submission.source.source, content_type="text/plain")


@require_POST
def abort_submission(request, submission):
    submission = get_object_or_404(Submission, id=int(submission))
    if not request.user.has_perm("judge.abort_any_submission") and (
        submission.rejudged_date is not None or request.profile != submission.user
    ):
        raise PermissionDenied()
    submission.abort()
    return HttpResponseRedirect(reverse("submission_status", args=(submission.id,)))
