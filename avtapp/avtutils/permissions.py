from django.contrib.auth.models import Permission
from django.db.models import Q

from rest_framework.permissions import BasePermission

is_admin_perms = ('auth.role_administrator',)


class IsAuthenticated(BasePermission):
    """
    Allows access only to authenticated users.
    """

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated)


class AVTGroupPerm(BasePermission):
    def __init__(self, allowed_groups):
        self.allowed_groups = allowed_groups
        self.message = "Ooops! You do not have permissions to access this particular site"

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.groups.filter(
            name__in=self.allowed_groups).exists())


class AvtActionPerm(BasePermission):
    def __init__(self, allowed_perms):
        self.allowed_perms = allowed_perms
        self.message = "Ooops! You do not have permissions to access this particular site"

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and Permission.objects.filter(
            name__in=self.allowed_perms).filter(Q(user=request.user) | Q(group__user=request.user)).exists())
