from django.contrib import admin
from django.contrib.auth.models import Permission, Group
from . import models


# Register your models here.


@admin.register(models.Template)
class TemplateAdmin(admin.ModelAdmin):
    search_fields = ['name']
    list_display = ['id', 'name','language', 'short_text', 'args', 'args_required']
    list_display_links = ['id']
    list_filter = []

    def short_text(self, obj):
        return f'{obj.text[:200] if obj.text else "n/a"}'


@admin.register(models.UploadFile)
class TemplateAdmin(admin.ModelAdmin):
    search_fields = ['name', 'file']
    list_display = ['id', 'name', 'hash', 'owner', 'file', 'last_update']
    list_display_links = ['id']
    list_filter = []

@admin.register(models.PiplineConfiguration)
class PiplineConfigurationAdmin(admin.ModelAdmin):
    search_fields = ['name']
    list_display = ['name', 'attributes', 'created_on', 'modified_on']
    list_display_links = ['name']
    list_filter = []

@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    search_fields = ['name', 'content_type__app_label', 'codename']
    list_display = ['id', 'name', 'content_type', 'codename', 'perm_name', 'groups']
    list_display_links = ['id']
    list_filter = []

    def perm_name(self, obj):
        ct = obj.content_type.app_label
        name = obj.codename
        return "%s.%s" % (ct, name)

    def groups(self, obj):
        return ';'.join(sorted([_.name for _ in Group.objects.filter(permissions__id=obj.id)]))
