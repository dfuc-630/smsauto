from django.db import models


class CampaignStatus(models.TextChoices):
    pending = 'pending', 'Pending'
    running = 'running', 'Running'
    wait_timeout = 'wait_tout', 'Wait for timeout message'
    done = 'done', 'Done'
    failed = 'failed', 'Failed'
    cancelled = 'cancelled', 'Cancelled'


class CWorkerStatus(models.TextChoices):
    pending = 'pending', 'Pending'
    retry = 'retry', 'Retry'
    running = 'running', 'Running'
    done = 'done', 'Done'
    failed = 'failed', 'Failed'
    cancelled = 'cancelled', 'Cancelled'
