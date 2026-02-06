from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser

User = get_user_model()


class LocalDevModelAdmin(admin.ModelAdmin):
    def has_module_permission(self, request):
        return True

    def has_add_permission(self, request):
        return True

    def has_change_permission(self, request, obj=None):
        return True

    def has_delete_permission(self, request, obj=None):
        return True

    def has_view_permission(self, request, obj=None):
        return True

    def log_addition(self, request, object, message):
        pass

    def log_change(self, request, object, message):
        pass

    def log_deletion(self, request, object, object_repr):
        pass


class LocalDevAdminSite(admin.AdminSite):
    site_header = "Local Development Admin"
    site_title = "Local Dev"
    index_title = "Local Development Administration"

    def has_permission(self, request):
        return True

    def _force_login_user(self, request):
        if isinstance(request.user, AnonymousUser):
            user = User.objects.filter(is_superuser=True).first()
            if not user:
                user = User.objects.create_superuser(
                    username="devadmin",
                    email="dev@local.dev",
                    password="dev123456"
                )
            request.user = user

    def each_context(self, request):
        self._force_login_user(request)
        return super().each_context(request)

    def get_app_list(self, request, app_label=None):
        self._force_login_user(request)
        app_dict = self._build_app_dict(request, app_label)
        return sorted(app_dict.values(), key=lambda x: x["name"])
