# admin_dev.py - Custom admin for local development
from django.contrib import admin
from django.contrib.auth.models import AnonymousUser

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


class LocalDevAdminSite(admin.AdminSite):
    site_header = "Local Development Admin"
    site_title = "Local Dev"
    index_title = "Local Development Administration"

    def has_permission(self, request):
        return True
    def get_app_list(self, request, app_label=None):
        app_dict = self._build_app_dict(request, app_label)
        return sorted(app_dict.values(), key=lambda x: x["name"])