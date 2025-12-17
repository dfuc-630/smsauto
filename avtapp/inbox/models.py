from django.db import models


class Inbox(models.Model):
    phone = models.CharField(max_length=20)
    content = models.TextField()
    received_phone = models.CharField(max_length=20)
    received_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    original_date = models.DateTimeField(null=True, blank=True)
    is_read = models.BooleanField(default=False)


    def __str__(self):
        return f"{self.phone} - {self.content[:50]}..."