from django.contrib import admin
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import User
from django.contrib.flatpages.models import FlatPage
from django.contrib.redirects.admin import RedirectAdmin
from django.contrib.redirects.models import Redirect
from django.contrib.sites.admin import SiteAdmin
from django.contrib.sites.models import Site
from impersonate.admin import ImpersonationLogAdmin
from impersonate.models import ImpersonationLog
from social_django.admin import UserSocialAuthOption
from social_django.models import UserSocialAuth

from judge.admin.achievement import AchievementAdmin
from judge.admin.backup import TelegramBackupAdmin
from judge.admin.comments import CommentAdmin
from judge.admin.contest import ContestAdmin, ContestParticipationAdmin, ContestSubmissionAdmin, ContestTagAdmin
from judge.admin.curriculum import CurriculumAdmin
from judge.admin.database import DatabaseAdmin
from judge.admin.interface import (
    BlogPostAdmin,
    CourseAdmin,
    FlatPageAdmin,
    LicenseAdmin,
    LogAdmin,
    LogEntryAdmin,
    NavigationBarAdmin,
)
from judge.admin.learning import PathStageAdmin
from judge.admin.organization import OrganizationAdmin, OrganizationRequestAdmin
from judge.admin.problem import LogDownloadTestCaseAdmin, ProblemAdmin, PublicSolutionAdmin
from judge.admin.profile import ProfileAdmin, UserAdmin
from judge.admin.runtime import JudgeAdmin, LanguageAdmin
from judge.admin.site_copy import SiteCopyAdmin
from judge.admin.submission import SubmissionAdmin
from judge.admin.taxon import ProblemClassAdmin, ProblemGroupAdmin, ProblemTypeAdmin, SchoolYearAdmin
from judge.admin.theme import SiteThemeAdmin
from judge.admin.ticket import TicketAdmin
from judge.admin.video import VideoAdmin
from judge.admin.wiki import WikiPageAdmin
from judge.models import (
    Achievement,
    BlogPost,
    Comment,
    CommentLock,
    Contest,
    ContestLevel,
    ContestParticipation,
    ContestSubmission,
    ContestTag,
    CourseModel,
    Curriculum,
    DatabaseChange,
    Judge,
    Language,
    License,
    Log,
    MiscConfig,
    NavigationBar,
    Organization,
    OrganizationRequest,
    PathStage,
    Problem,
    ProblemClass,
    ProblemGroup,
    ProblemType,
    Profile,
    SchoolYear,
    SiteCopy,
    SiteTheme,
    Submission,
    TelegramBackup,
    Ticket,
    Video,
    WikiPage,
)
from judge.models.problem_data import LogDownloadTestCase, PublicSolution
from judge.utils.super_admin import super_admin_only

admin.site.register(Achievement, AchievementAdmin)
admin.site.register(BlogPost, BlogPostAdmin)
admin.site.register(Comment, CommentAdmin)
admin.site.register(CommentLock)
admin.site.register(Contest, ContestAdmin)
admin.site.register(ContestSubmission, ContestSubmissionAdmin)
admin.site.register(ContestLevel)
admin.site.register(ContestParticipation, ContestParticipationAdmin)
admin.site.register(ContestTag, ContestTagAdmin)
admin.site.unregister(FlatPage)
admin.site.register(FlatPage, FlatPageAdmin)
admin.site.register(Judge, JudgeAdmin)
admin.site.register(Language, LanguageAdmin)
admin.site.register(License, LicenseAdmin)
admin.site.register(SiteTheme, SiteThemeAdmin)
admin.site.register(DatabaseChange, super_admin_only(DatabaseAdmin))
admin.site.register(TelegramBackup, super_admin_only(TelegramBackupAdmin))
admin.site.register(SiteCopy, super_admin_only(SiteCopyAdmin))
admin.site.register(NavigationBar, NavigationBarAdmin)
admin.site.register(Organization, OrganizationAdmin)
admin.site.register(OrganizationRequest, OrganizationRequestAdmin)
admin.site.register(PathStage, PathStageAdmin)
admin.site.register(Problem, ProblemAdmin)
admin.site.register(ProblemGroup, ProblemGroupAdmin)
admin.site.register(ProblemType, ProblemTypeAdmin)
admin.site.register(ProblemClass, ProblemClassAdmin)
admin.site.register(Profile, ProfileAdmin)
admin.site.register(SchoolYear, SchoolYearAdmin)
admin.site.register(Submission, SubmissionAdmin)
admin.site.register(Ticket, TicketAdmin)
admin.site.register(Video, VideoAdmin)
admin.site.register(WikiPage, WikiPageAdmin)
admin.site.register(CourseModel, CourseAdmin)
admin.site.register(PublicSolution, PublicSolutionAdmin)
admin.site.register(Curriculum, CurriculumAdmin)
admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.register(LogDownloadTestCase, LogDownloadTestCaseAdmin)

# "System settings" in the menu and everything below it
admin.site.register(MiscConfig, super_admin_only(admin.ModelAdmin))
admin.site.register(LogEntry, super_admin_only(LogEntryAdmin))
admin.site.register(Log, super_admin_only(LogAdmin))
for model, model_admin in (
    (Site, SiteAdmin),
    (Redirect, RedirectAdmin),
    (ImpersonationLog, ImpersonationLogAdmin),
    (UserSocialAuth, UserSocialAuthOption),
):
    admin.site.unregister(model)
    admin.site.register(model, super_admin_only(model_admin))
