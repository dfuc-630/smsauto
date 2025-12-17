from django.contrib import admin
from .models import SmsActivityLog


@admin.register(SmsActivityLog)
class SmsActivityLogAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "sender",
        "message",
        "sender_phone",
        "receiver_phone",
        "status",
        "sms_count",
        "internal_sms_left",
        "external_sms_left",
        "pre_balance",
        "after_balance",
        "created_at",
    )
    list_filter = ("status", "created_at", "sender")
    search_fields = ("sender_phone", "receiver_phone", "message")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)

    fieldsets = (
        ("Thông tin gửi/nhận", {
            "fields": ("sender", "sender_phone", "receiver_phone", "message", "status", "sms_count")
        }),
        ("Khuyến mại & số dư", {
            "fields": (
                "internal_sms_left",
                "external_sms_left",
                "pre_balance",
                "after_balance",
            )
        }),
        ("Khác", {
            "fields": ("created_at",),
        }),
    )
