# conversations/admin.py
from django.contrib import admin
from .models import Conversation, ConversationMessage


class ConversationMessageInline(admin.TabularInline):
    """
    Cho phép hiển thị và chỉnh sửa nhanh các tin nhắn trong một Conversation.
    """
    model = ConversationMessage
    extra = 0
    fields = ("content", "timestamp", "type", "status", "is_read")
    readonly_fields = ("timestamp",)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "phone_sender",
        "sms_sender",
        "contact",
        "last_message_preview",
        "last_message_timestamp",
        "last_message_type",
        "last_message_status",
        "is_read",
        "updated_at",
    )
    list_filter = ("last_message_type", "last_message_status", "is_read")
    search_fields = ("phone_sender", "sms_sender", "contact__name")
    readonly_fields = ("updated_at", "last_message_timestamp")
    inlines = [ConversationMessageInline]

    def last_message_preview(self, obj):
        if obj.last_message_content:
            return (obj.last_message_content[:50] + "...") if len(obj.last_message_content) > 50 else obj.last_message_content
        return ""
    last_message_preview.short_description = "Last message"


@admin.register(ConversationMessage)
class ConversationMessageAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "conversation",
        "short_content",
        "timestamp",
        "type",
        "status",
        "is_read",
    )
    list_filter = ("type", "status", "is_read")
    search_fields = ("content", "conversation__phone_sender", "conversation__sms_sender")
    readonly_fields = ("timestamp",)

    def short_content(self, obj):
        return (obj.content[:50] + "...") if len(obj.content) > 50 else obj.content
    short_content.short_description = "Content"
