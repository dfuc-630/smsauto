from functools import wraps
from urllib.parse import urlparse

from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, HttpResponseNotFound, HttpResponseBadRequest
from django.contrib.auth import REDIRECT_FIELD_NAME
from django.core.exceptions import PermissionDenied
# from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import resolve_url


def user_passes_test(
        test_func, login_url=None, redirect_field_name=REDIRECT_FIELD_NAME
):
    """
    Decorator for views that checks that the user passes the given test,
    redirecting to the log-in page if necessary. The test should be a callable
    that takes the user object and returns True if the user passes.
    """

    def decorator(view_func):
        @wraps(view_func)
        def _wrapper_view(request, *args, **kwargs):
            if test_func(request.user):
                return view_func(request, *args, **kwargs)
            return JsonResponse(status=403, data={'error': 1403, 'message': 'Forbidden'})

        return _wrapper_view

    return decorator


def avt_permission_required(groups=None, perm=None, login_url=None, raise_exception=False):
    """
    Decorator for views that checks whether a user has a particular permission
    enabled, redirecting to the log-in page if necessary.
    If the raise_exception parameter is given the PermissionDenied exception
    is raised.
    """

    def check_perms(user):
        if isinstance(perm, str):
            perms = (perm,)
        else:
            perms = perm

        if user.is_superuser:
            raise PermissionDenied('Superusers are not allowed to access API.')
        # First check if the user has the permission (even anon users)
        if user.has_perms(perms):
            return True

        # In case the 403 handler should be called raise the exception
        if raise_exception:
            raise PermissionDenied
        # As the last resort, show the login form
        return False

    return user_passes_test(check_perms)

def block_superuser(view_func):
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_superuser:
            return JsonResponse({'detail': 'Superusers are not allowed to access this API.'}, status=403)
        return view_func(request, *args, **kwargs)
    return _wrapped_view