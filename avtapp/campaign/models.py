# models.py
# from Tools.scripts.patchcheck import status
from django.db import models
from django.contrib.auth.models import User
import uuid
from django.core.validators import URLValidator
from .models_enum import CampaignStatus, CWorkerStatus


class Campaign(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    message = models.TextField()
    phone_numbers = models.JSONField(default=list)  # Store array of phone numbers
    sender_phone = models.CharField(max_length=20)
    status = models.CharField(max_length=10, choices=CampaignStatus.choices, default=CampaignStatus.pending,
                              db_index=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    delay_ms = models.IntegerField(default=60000)  # Default 60 seconds

    upload_file_url = models.CharField(max_length=255, null=True, blank=True, validators=[URLValidator()], )
    cancelled = models.BooleanField(default=False)
    stop_when_failed = models.BooleanField(default=False)
    continue_when_failed = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    allowed_carrier = models.JSONField(
        default=list,
        help_text="Danh sách tên các nhà mạng được phép, ví dụ: ['Viettel', 'Mobifone', 'Vinaphone']"
    )

    class Meta:
        ordering = ["-updated_at"]  # sort mặc định mới nhất trước

    def __str__(self):
        return self.name

    def to_dict(self):
        return {
            'id': str(self.id),
            'name': self.name,
            'message': self.message,
            'phone_numbers': self.phone_numbers,
            'sender_phone': self.sender_phone,
            'status': self.status,
            'scheduled_at': self.scheduled_at,
            'delay_ms': self.delay_ms,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
            'upload_file_url': self.upload_file_url,
            'cancelled': bool(self.cancelled),
            'stop_when_failed': bool(self.stop_when_failed),
            'continue_when_failed': bool(self.continue_when_failed),
            'allowed_carrier': self.allowed_carrier
        }


class CampaignWorker(models.Model):
    campaign = models.OneToOneField(Campaign, on_delete=models.RESTRICT, db_index=True, related_name='campaign_worker')
    name = models.CharField(max_length=255, db_index=True, blank=True, null=True)
    status = models.CharField(max_length=10, choices=CWorkerStatus.choices, default=CWorkerStatus.pending,
                              db_index=True)

    last_error = models.TextField(default='')  # record infor for debug

    count_sent = models.IntegerField(default=0, db_index=True)
    count_fail = models.IntegerField(default=0, db_index=True)
    count_error = models.IntegerField(default=0, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    def save(self, *args, **kwargs):
        if not self.name:
            self.name = self.campaign.name
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
