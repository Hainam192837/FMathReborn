def is_super_admin(request):
    """Whether the person has the site's own flag, which only the owner gets, not just Django's superuser status."""
    profile = getattr(request.user, "profile", None)
    return request.user.is_active and profile is not None and profile.super_admin


def may_change_account(request, user):
    """
    Superusers may change every account but that of a super admin: with a new password or email address for it they
    would soon be the super admin themselves.
    """
    profile = getattr(user, "profile", None)
    return profile is None or not profile.super_admin or is_super_admin(request)


def super_admin_only(model_admin):
    """The same admin pages, closed to everybody else, other superusers included."""

    class SuperAdminOnly(model_admin):
        def has_module_permission(self, request):
            return is_super_admin(request) and super().has_module_permission(request)

        def has_view_permission(self, request, obj=None):
            return is_super_admin(request) and super().has_view_permission(request, obj)

        def has_add_permission(self, request):
            return is_super_admin(request) and super().has_add_permission(request)

        def has_change_permission(self, request, obj=None):
            return is_super_admin(request) and super().has_change_permission(request, obj)

        def has_delete_permission(self, request, obj=None):
            return is_super_admin(request) and super().has_delete_permission(request, obj)

    return SuperAdminOnly
