from django.db import models
from django.utils.translation import gettext_lazy as _


class MessageStatus(models.TextChoices):
    draft = '1', _('Draft')
    pending = '2', _('Pending Approval')
    rejected = '3', _('Rejected')
    cancelled = '4', _('Cancelled')
    scheduled = '5', _('Scheduled to Send')
    sent = '6', _('Sent')
    sending_fail = '7', _('Sending Failed')
    completed = '8', _('Completed')
    delivered = '9', _('Delivered')
    read = '10', _('Read')
    clicked = '11', _('Clicked')
    reply = '12', _('Reply')
