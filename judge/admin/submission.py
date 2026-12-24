from functools import partial
from operator import itemgetter

from django.conf import settings
from django.contrib import admin, messages
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404
from django.urls import path
from django.utils.html import format_html
from django.utils.translation import gettext, ngettext, pgettext
from django.utils.translation import gettext_lazy as _

from django_ace import AceWidget
from judge.admin.cells import kilobytes, result_cell, seconds
from judge.admin_panel import get_result_code
from judge.models import (
    ContestParticipation,
    ContestProblem,
    ContestSubmission,
    Profile,
    Submission,
    SubmissionSource,
    SubmissionTestCase,
)
from judge.utils.raw_sql import use_straight_join


class SubmissionStatusFilter(admin.SimpleListFilter):
    parameter_name = title = "status"
    __lookups = (("None", _("None")), ("NotDone", _("Not done")), ("EX", _("Exceptional"))) + Submission.STATUS
    __handles = set(map(itemgetter(0), Submission.STATUS))

    def lookups(self, request, model_admin):
        return self.__lookups

    def queryset(self, request, queryset):
        if self.value() == "None":
            return queryset.filter(status=None)
        elif self.value() == "NotDone":
            return queryset.exclude(status__in=["D", "IE", "CE", "AB"])
        elif self.value() == "EX":
            return queryset.exclude(status__in=["D", "CE", "G", "AB"])
        elif self.value() in self.__handles:
            return queryset.filter(status=self.value())


class SubmissionResultFilter(admin.SimpleListFilter):
    parameter_name = title = "result"
    __lookups = (("None", _("None")), ("BAD", _("Unaccepted"))) + Submission.RESULT
    __handles = set(map(itemgetter(0), Submission.RESULT))

    def lookups(self, request, model_admin):
        return self.__lookups

    def queryset(self, request, queryset):
        if self.value() == "None":
            return queryset.filter(result=None)
        elif self.value() == "BAD":
            return queryset.exclude(result="AC")
        elif self.value() in self.__handles:
            return queryset.filter(result=self.value())


class SubmissionTestCaseInline(admin.TabularInline):
    fields = ("case", "batch", "result_column", "execution_time", "pretty_memory", "points", "total")
    readonly_fields = ("case", "batch", "total", "result_column", "execution_time", "pretty_memory")
    model = SubmissionTestCase
    can_delete = False
    max_num = 0

    def result_column(self, obj):
        return result_cell(obj.status, obj.get_status_display())

    result_column.short_description = _("Result")

    def execution_time(self, obj):
        return seconds(obj.time)

    execution_time.short_description = _("Time")

    def pretty_memory(self, obj):
        return kilobytes(obj.memory)

    pretty_memory.short_description = _("Memory")


class ContestSubmissionInline(admin.StackedInline):
    fields = ("problem", "participation", "points")
    model = ContestSubmission

    def get_formset(self, request, obj=None, **kwargs):
        kwargs["formfield_callback"] = partial(self.formfield_for_dbfield, request=request, obj=obj)
        return super(ContestSubmissionInline, self).get_formset(request, obj, **kwargs)

    def formfield_for_dbfield(self, db_field, **kwargs):
        submission = kwargs.pop("obj", None)
        label = None
        if submission:
            if db_field.name == "participation":
                kwargs["queryset"] = ContestParticipation.objects.filter(
                    user=submission.user, contest__problems=submission.problem
                ).only("id", "contest__name")

                def _label(obj):
                    return obj.contest.name

                label = _label
            elif db_field.name == "problem":
                kwargs["queryset"] = ContestProblem.objects.filter(problem=submission.problem).only(
                    "id", "problem__name", "contest__name"
                )

                def _label(obj):
                    return pgettext("contest problem", "%(problem)s in %(contest)s") % {
                        "problem": obj.problem.name,
                        "contest": obj.contest.name,
                    }

                label = _label
        field = super(ContestSubmissionInline, self).formfield_for_dbfield(db_field, **kwargs)
        if label is not None:
            field.label_from_instance = label
        return field


class SubmissionSourceInline(admin.StackedInline):
    fields = ("source",)
    model = SubmissionSource
    can_delete = False
    extra = 0

    def get_formset(self, request, obj=None, **kwargs):
        kwargs.setdefault("widgets", {})["source"] = AceWidget(
            mode=obj and obj.language.ace, theme=request.profile.ace_theme
        )
        return super().get_formset(request, obj, **kwargs)


class SubmissionAdmin(admin.ModelAdmin):
    change_form_template = "admin/judge/submission/change_form.html"
    readonly_fields = (
        "user",
        "problem",
        "date",
        "judged_date",
        "execution_time",
        "pretty_memory",
        "points",
        "result_column",
        "case_points",
        "case_total",
        "judged_on",
    )
    fields = (
        "user",
        "problem",
        "date",
        "judged_date",
        "locked_after",
        "result_column",
        "execution_time",
        "pretty_memory",
        "points",
        "language",
        "case_points",
        "case_total",
        "judged_on",
        "error",
    )
    actions = ("judge", "recalculate_score")
    list_display = (
        "id",
        "result_column",
        "problem_column",
        "user_column",
        "language_column",
        "execution_time",
        "pretty_memory",
        "points",
        "judge_column",
    )
    list_filter = ("language", SubmissionStatusFilter, SubmissionResultFilter)
    search_fields = ("problem__code", "problem__name", "user__user__username")
    actions_on_top = True
    actions_on_bottom = True
    inlines = [SubmissionSourceInline, SubmissionTestCaseInline, ContestSubmissionInline]

    def get_readonly_fields(self, request, obj=None):
        fields = self.readonly_fields
        if not request.user.has_perm("judge.lock_submission"):
            fields += ("locked_after",)
        return fields

    def get_queryset(self, request):
        last_id = Submission.objects.order_by("id").values_list("id", flat=True).last() or 0
        queryset = (
            Submission.objects.filter(pk__gt=last_id - 50000)
            .select_related("problem", "user__user", "language")
            .only(
                "problem__code",
                "problem__name",
                "user__user__username",
                "language__name",
                "time",
                "memory",
                "points",
                "status",
                "result",
                "locked_after",
            )
        )
        use_straight_join(queryset)
        if not request.user.has_perm("judge.edit_all_problem"):
            id = request.profile.id
            queryset = queryset.filter(Q(problem__authors__id=id) | Q(problem__curators__id=id)).distinct()
        return queryset

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        if not request.user.has_perm("judge.edit_own_problem"):
            return False
        if request.user.has_perm("judge.edit_all_problem") or obj is None:
            return True
        return obj.problem.is_editor(request.profile)

    def lookup_allowed(self, key, value):
        return super(SubmissionAdmin, self).lookup_allowed(key, value) or key in ("problem__code",)

    def judge(self, request, queryset):
        if not request.user.has_perm("judge.rejudge_submission") or not request.user.has_perm("judge.edit_own_problem"):
            self.message_user(
                request, gettext("You do not have the permission to rejudge submissions."), level=messages.ERROR
            )
            return
        queryset = queryset.order_by("id")
        if (
            not request.user.has_perm("judge.rejudge_submission_lot")
            and queryset.count() > settings.DMOJ_SUBMISSIONS_REJUDGE_LIMIT
        ):
            self.message_user(
                request,
                gettext("You do not have the permission to rejudge THAT many submissions."),
                level=messages.ERROR,
            )
            return
        if not request.user.has_perm("judge.edit_all_problem"):
            id = request.profile.id
            queryset = queryset.filter(Q(problem__authors__id=id) | Q(problem__curators__id=id))
        judged = len(queryset)
        for model in queryset:
            model.judge(rejudge=True, batch_rejudge=True)
        self.message_user(
            request,
            ngettext(
                "%d submission was successfully scheduled for rejudging.",
                "%d submissions were successfully scheduled for rejudging.",
                judged,
            )
            % judged,
        )

    judge.short_description = _("Rejudge the selected submissions")

    def recalculate_score(self, request, queryset):
        if not request.user.has_perm("judge.rejudge_submission"):
            self.message_user(
                request, gettext("You do not have the permission to rejudge submissions."), level=messages.ERROR
            )
            return
        submissions = list(
            queryset.defer(None)
            .select_related(None)
            .select_related("problem")
            .only("points", "case_points", "case_total", "problem__partial", "problem__points")
        )
        for submission in submissions:
            submission.points = round(
                submission.case_points / submission.case_total * submission.problem.points
                if submission.case_total
                else 0,
                1,
            )
            if not submission.problem.partial and submission.points < submission.problem.points:
                submission.points = 0
            submission.save()
            submission.update_contest()

        for profile in Profile.objects.filter(id__in=queryset.values_list("user_id", flat=True).distinct()):
            profile.calculate_points()
            cache.delete("user_complete:%d" % profile.id)
            cache.delete("user_attempted:%d" % profile.id)

        for participation in ContestParticipation.objects.filter(
            id__in=queryset.values_list("contest__participation_id")
        ).prefetch_related("contest"):
            participation.recompute_results()

        self.message_user(
            request,
            ngettext(
                "%d submission were successfully rescored.",
                "%d submissions were successfully rescored.",
                len(submissions),
            )
            % len(submissions),
        )

    recalculate_score.short_description = _("Rescore the selected submissions")

    def result_column(self, obj):
        code = get_result_code(obj)
        return result_cell(code, Submission.USER_DISPLAY_CODES.get(code, code))

    result_column.short_description = _("Result")
    result_column.admin_order_field = "result"

    def problem_column(self, obj):
        return format_html(
            '<span class="table-pair">{} <small>{}</small></span>', obj.problem.name, obj.problem.code
        )

    problem_column.short_description = _("Problem")
    problem_column.admin_order_field = "problem__name"

    def user_column(self, obj):
        return obj.user.user.username

    user_column.admin_order_field = "user__user__username"
    user_column.short_description = _("User")

    def execution_time(self, obj):
        return seconds(obj.time)

    execution_time.short_description = _("Time")
    execution_time.admin_order_field = "time"

    def pretty_memory(self, obj):
        return kilobytes(obj.memory)

    pretty_memory.admin_order_field = "memory"
    pretty_memory.short_description = _("Memory")

    def language_column(self, obj):
        return obj.language.name

    language_column.admin_order_field = "language__name"
    language_column.short_description = _("Language")

    def judge_column(self, obj):
        if obj.is_locked:
            return format_html('<span class="row-note">{}</span>', gettext("Locked"))
        # A button and not a link, because opening the address already judges again.
        return format_html(
            '<button type="button" class="row-btn" onclick="location.href=\'{}/judge/\'">{}</button>',
            obj.id,
            gettext("Rejudge"),
        )

    judge_column.short_description = ""

    def get_urls(self):
        return [
            path("<int:id>/judge/", self.judge_view, name="judge_submission_rejudge"),
        ] + super(SubmissionAdmin, self).get_urls()

    def judge_view(self, request, id):
        if not request.user.has_perm("judge.rejudge_submission") or not request.user.has_perm("judge.edit_own_problem"):
            raise PermissionDenied()
        submission = get_object_or_404(Submission, id=id)
        if not request.user.has_perm("judge.edit_all_problem") and not submission.problem.is_editor(request.profile):
            raise PermissionDenied()
        submission.judge(rejudge=True)
        return HttpResponseRedirect(request.META.get("HTTP_REFERER", "/"))
