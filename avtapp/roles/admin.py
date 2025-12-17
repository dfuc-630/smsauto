from django.contrib import admin
from .models import Role, Permission


# @admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ('name', 'method', 'api_path', 'module', 'created_at')
    search_fields = ('name', 'api_path', 'module')
    list_filter = ('method', 'module', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'module')
        }),
        ('API Details', {
            'fields': ('method', 'api_path')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'description_preview', 'permissions_count', 'created_at', 'updated_at')
    search_fields = ('name', 'description')
    list_filter = ('created_at', 'updated_at')
    readonly_fields = ('created_at', 'updated_at', 'created_by')
    filter_horizontal = ('permissions',)
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description')
        }),
        ('Permissions', {
            'fields': ('permissions',)
        }),
        ('Metadata', {
            'fields': ('created_by',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def description_preview(self, obj):
        return obj.description[:50] + '...' if len(obj.description) > 50 else obj.description
    description_preview.short_description = 'Description Preview'
    
    def permissions_count(self, obj):
        return obj.permissions.count()
    permissions_count.short_description = 'Permissions Count'
    
    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('permissions')
    
    def delete_model(self, request, obj):
        """Override delete to prevent deletion of ADMIN role"""
        if obj.name == 'ADMIN':
            from django.contrib import messages
            messages.error(request, "Không thể xóa role ADMIN")
            return
        super().delete_model(request, obj)
    
    def delete_queryset(self, request, queryset):
        """Override bulk delete to prevent deletion of ADMIN role"""
        admin_roles = queryset.filter(name='ADMIN')
        if admin_roles.exists():
            from django.contrib import messages
            messages.error(request, "Không thể xóa role ADMIN")
            queryset = queryset.exclude(name='ADMIN')
        super().delete_queryset(request, queryset)