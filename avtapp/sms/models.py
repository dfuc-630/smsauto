# sms/models.py
from django.db import models
from django.contrib.auth.models import User
import uuid
from campaign.models import Campaign
from .models_enum import SmsStatus
from .models_validator import phone_regex


class Sms(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pic = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True, db_index=True)

    campaign = models.ForeignKey(
        Campaign, related_name="sms_messages", on_delete=models.RESTRICT, null=True, blank=True, db_index=True)

    phone_number = models.CharField(validators=[phone_regex], max_length=17, blank=False)
    sender_phone = models.CharField(validators=[phone_regex], max_length=17, blank=False)

    status = models.CharField(max_length=30, choices=SmsStatus.choices, default=SmsStatus.pending, db_index=True)
    message = models.TextField(blank=False)
    sent_at = models.DateTimeField(null=True, blank=True)
    request_id = models.CharField(max_length=64, null=True, blank=True, unique=True)

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-updated_at"]  # sort mặc định mới nhất trước

    def __str__(self):
        return f"SMS to {self.phone_number} - {self.status}"

    def to_dict(self):
        return {
            "id": str(self.id),
            "campaign_id": str(self.campaign.id) if self.campaign else None,
            "phone_number": self.phone_number,
            "sender_phone": self.sender_phone,
            "message": self.message,
            "status": self.status,
            "sent_at": self.sent_at,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "request_id": self.request_id
        }
