from django.db import models
from django.utils import timezone


class SmsActivityLog(models.Model):
    STATUS_CHOICES = (
        ("success", "Success"),
        ("failed", "Failed"),
        ("unknown", "Unknown"),
        ("sent", "Sent"),
        ("precondition_failed", "Precondition Failed"),
        ("timeout", "Timeout"),
        ("error", "Error"),
    )

    sender = models.ForeignKey(
        "senders.Sender",
        on_delete=models.CASCADE,
        related_name="sms_logs",
        help_text="Sender thực hiện gửi SMS"
    )
    sender_phone = models.CharField(max_length=20, help_text="Số điện thoại gửi")
    receiver_phone = models.CharField(max_length=20, help_text="Số điện thoại nhận")
    message = models.TextField(help_text="Nội dung tin nhắn")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="unknown")
    sms_count = models.PositiveIntegerField(default=1, help_text="Số SMS đã gửi")
    internal_sms_left = models.PositiveIntegerField(default=0, help_text="Số SMS nội mạng còn lại")
    external_sms_left = models.PositiveIntegerField(default=0, help_text="Số SMS ngoại mạng còn lại")

    pre_balance = models.FloatField(null=True, blank=True, help_text="Số dư trước khi gửi")
    after_balance = models.FloatField(null=True, blank=True, help_text="Số dư sau khi gửi")

    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.sender_phone} → {self.receiver_phone} ({self.status})"
