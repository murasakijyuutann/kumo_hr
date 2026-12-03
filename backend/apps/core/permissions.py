from rest_framework.permissions import SAFE_METHODS, BasePermission

HR_ADMIN_GROUP = "HR Admin"


def is_hr_admin(user):
    return user.is_authenticated and user.groups.filter(name=HR_ADMIN_GROUP).exists()


class IsHRAdmin(BasePermission):
    def has_permission(self, request, view):
        return is_hr_admin(request.user)


class IsSelfOrHR(BasePermission):
    """Object access for HR, or for the user who owns the object (obj.user or obj.member.user)."""

    def has_object_permission(self, request, view, obj):
        if is_hr_admin(request.user):
            return True
        owner = getattr(obj, "user", None)
        if owner is None and hasattr(obj, "member"):
            owner = obj.member.user
        return owner == request.user


class ReadOnly(BasePermission):
    def has_permission(self, request, view):
        return request.method in SAFE_METHODS