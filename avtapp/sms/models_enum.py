from django.db import models


class SmsStatus(models.TextChoices):
    pending = 'pending', 'Pending'
    sending = 'sending', 'Sending'
    sent = 'sent', 'Sent'
    failed = 'failed', 'Failed'
    timeout = 'timeout', 'Timeout'
    precondition_failed = 'precondition_failed', 'Precondition Failed'


