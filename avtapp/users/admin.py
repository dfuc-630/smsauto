# users/admin.py
from django.contrib import admin
from .models import User, Role

# @admin.register(Role)
# class RoleAdmin(admin.ModelAdmin):
#     list_display = ['name', 'description', 'created_at']
#     list_filter = ['created_at']
#     search_fields = ['name', 'description']
#     readonly_fields = ['id', 'created_at', 'updated_at']
    
#     fieldsets = (
#         ('Role Information', {
#             'fields': ('id', 'name', 'description')
#         }),
#         ('Timestamps', {
#             'fields': ('created_at', 'updated_at'),
#             'classes': ('collapse',)
#         }),
#     )

@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'age', 'role', 'created_at']
    list_filter = ['role', 'age', 'created_at']
    search_fields = ['name', 'email']
    readonly_fields = ['id', 'password', 'created_at', 'updated_at']
    list_per_page = 25
    date_hierarchy = 'created_at'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('role')
    
    fieldsets = (
        ('User Information', {
            'fields': ('id', 'name', 'email', 'age')
        }),
        ('Access Control', {
            'fields': ('role', 'password')
        }),
        ('Additional Info', {
            'fields': ('avatar', 'refresh_token'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def save_model(self, request, obj, form, change):
        # If password is changed, it will be hashed in the model's save method
        super().save_model(request, obj, form, change)