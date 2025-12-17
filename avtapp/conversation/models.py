# conversations/models.py
from django.db import models
from django.utils import timezone
from contact.models import Contact, normalize_phone
from django.db.models import F
from .models_enum import MessageType


class Conversation(models.Model):
    """
    Đại diện cho một cuộc hội thoại giữa phone_sender (số điện thoại hệ thống)
    và sms_sender (số điện thoại khách hàng/cư dân).
    """
    phone_sender = models.CharField(max_length=20, db_index=True)
    sms_sender = models.CharField(max_length=20, db_index=True)

    # Liên kết với contact nếu có
    contact = models.ForeignKey(
        Contact,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="conversations"
    )

    # Tin nhắn cuối cùng
    last_message_id = models.UUIDField(null=True, blank=True)
    last_message_content = models.TextField(null=True, blank=True)
    last_message_timestamp = models.DateTimeField(null=True, blank=True)
    last_message_type = models.CharField(max_length=10, choices=MessageType.choices, null=True, blank=True)
    last_message_status = models.CharField(max_length=20, null=True, blank=True)
    unread_count = models.PositiveIntegerField(default=0)
    is_read = models.BooleanField(default=False)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("phone_sender", "sms_sender")
        ordering = ["-last_message_timestamp"]
        indexes = [
            models.Index(fields=['last_message_type', 'last_message_timestamp']),
        ]

    def __str__(self):
        return f"Conversation {self.phone_sender} ↔ {self.sms_sender}"

    def add_message(self, content, id_code=None, timestamp=None, msg_type="inbound", status=None, is_read=False):
        """
        Thêm một tin nhắn mới vào conversation.
        Dùng khi có Sms hoặc Inbox mới.
        """
        if timestamp is None:
            timestamp = timezone.now()
        if id_code is not None:
            print("id_code in add_message:", id_code)
        # Tạo ConversationMessage
        message = ConversationMessage.objects.filter(conversation=self, id_code=id_code, type=msg_type).first()
        if not message:
            message = ConversationMessage.objects.create(
                conversation=self,
                id_code=id_code,
                content=content,
                timestamp=timestamp,
                type=msg_type,
                status=status,
                is_read=is_read,
            )
        # print("id_code:", id_code)
        # Cập nhật last message
        if self.last_message_timestamp is None or timestamp >= self.last_message_timestamp:
            self.last_message_id = id_code
            self.last_message_content = content
            self.last_message_timestamp = timestamp
            self.last_message_type = msg_type
            self.last_message_status = status
            if msg_type == "inbound" and not is_read:
                self.is_read = False

            self.save(update_fields=[
                "last_message_id", "last_message_content", "last_message_timestamp",
                "last_message_type", "last_message_status", "is_read", "updated_at"
            ])
        if msg_type == "inbound" and not is_read:
            Conversation.objects.filter(pk=self.pk).update(unread_count=F("unread_count") + 1)
            # self.refresh_from_db(fields=["unread_count"])
            self.unread_count += 1

        return message


class ConversationMessage(models.Model):
    """
    Tin nhắn trong một Conversation (gom cả inbound & outbound).
    """
    conversation = models.ForeignKey(
        Conversation,
        on_delete=models.CASCADE,
        related_name="messages"
    )
    id_code = models.UUIDField(null=True, blank=True)
    content = models.TextField()
    timestamp = models.DateTimeField(default=timezone.now)
    type = models.CharField(
        max_length=10,
        choices=[("inbound", "Inbound"), ("outbound", "Outbound")]
    )
    status = models.CharField(max_length=20, null=True, blank=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.type} - {self.content[:30]}"
