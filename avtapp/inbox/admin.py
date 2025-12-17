from django.contrib import admin
from .models import Inbox


# @admin.register(Sender)
# class SenderAdmin(admin.ModelAdmin):
#     list_display = ('phone_number', 'ip_address', 'created_at', 'updated_at')
#     search_fields = ('phone_number', 'ip_address')
#     list_filter = ('created_at', 'updated_at')
#     readonly_fields = ('created_at', 'updated_at')


@admin.register(Inbox)
class InboxAdmin(admin.ModelAdmin):
    list_display = ('id', 'phone', 'content_preview', 'received_phone', 'received_at', 'created_at', 'is_read', 'original_date')
    search_fields = ('phone', 'content', 'received_phone')
    list_filter = ('received_phone', 'received_at', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'received_at'
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Content Preview'