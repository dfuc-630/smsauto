# sms/admin.py
from django.contrib import admin
from .models import Sms


@admin.register(Sms)
class SmsAdmin(admin.ModelAdmin):
    list_display = ['phone_number', 'sender_phone', 'trigger_by', 'status', 'message_preview',
                    'sent_at_seconds', 'created_at_seconds']
    list_filter = ['status', 'created_at', 'sent_at']
    search_fields = ['phone_number', 'sender_phone', 'message', 'campaign__name', 'campaign__id']
    readonly_fields = ['id', 'created_at', 'updated_at', 'sent_at_seconds', 'created_at_seconds']
    list_per_page = 50
    date_hierarchy = 'created_at'

    def trigger_by(self, obj):
        return f'PIC:{obj.pic}' if obj.pic else f'Campaign:{obj.campaign}'

    def message_preview(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message

    message_preview.short_description = 'Message Preview'

    def sent_at_seconds(self, obj):
        return obj.sent_at.strftime("%Y-%m-%d %H:%M:%S") if obj.sent_at else "-"

    sent_at_seconds.admin_order_field = "sent_at"
    sent_at_seconds.short_description = "Sent At"

    def created_at_seconds(self, obj):
        return obj.created_at.strftime("%Y-%m-%d %H:%M:%S") if obj.created_at else "-"

    created_at_seconds.admin_order_field = "created_at"
    created_at_seconds.short_description = "Created At"

    fieldsets = (
        ('SMS Information', {
            'fields': ('id', 'campaign', 'phone_number', 'sender_phone')
        }),
        ('Content & Status', {
            'fields': ('message', 'status', 'sent_at', 'request_id')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at', 'sent_at_seconds', 'created_at_seconds'),
            'classes': ('collapse',)
        }),
    )
