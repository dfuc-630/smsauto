# admin.py
from django.contrib import admin
from .models import Campaign, CampaignWorker


# @admin.register(Sender)
# class SenderAdmin(admin.ModelAdmin):
#     list_display = ['phone_number', 'ip_address', 'created_at']
#     search_fields = ['phone_number']
#     list_filter = ['created_at']
#     readonly_fields = ['created_at', 'updated_at']

@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display = ['name', 'sender_phone', 'status', 'scheduled_at', 'created_at', 'upload_file_url']
    list_filter = ['status', 'created_at', 'scheduled_at']
    search_fields = ['name', 'sender_phone']
    readonly_fields = ['id', 'created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'message', 'sender_phone', 'allowed_carrier')
        }),
        ('Phone Numbers', {
            'fields': ('phone_numbers',),
            'classes': ('wide',)
        }),
        ('Campaign Settings', {
            'fields': ('status', 'delay_ms', 'scheduled_at', 'upload_file_url', 'stop_when_failed', 'cancelled',
                       'continue_when_failed')
        }),
        ('Timestamps', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    def get_readonly_fields(self, request, obj=None):
        readonly = list(self.readonly_fields)
        if obj and obj.status in ['running', 'done']:
            readonly.extend(['phone_numbers', 'sender_phone', 'delay_ms'])
        return readonly


@admin.register(CampaignWorker)
class CampaignWorkerAdmin(admin.ModelAdmin):
    list_display = ['name', 'campaign', 'status', 'count_sent', 'count_fail', 'count_error', 'updated_at']
    list_filter = ['status']
    search_fields = ['name']
    readonly_fields = ['id', 'created_at', 'updated_at']
