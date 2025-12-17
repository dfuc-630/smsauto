from django.db import models
from django.utils.translation import gettext_lazy as _


class SenderType(models.TextChoices):
    dcom = "dcom", "DcomSms"
    http = "http", "HttpSms"


class SenderStatus(models.TextChoices):
    # [('1', 'EN'), ('2', 'VI')]
    sending = 'sending', _('Sending')
    after_sent = 'after_sent', _('After Sent')
    ok = 'ok', _('OK')
    locked = 'locked', _('Locked')


class Carrier(models.TextChoices):
    # [('1', 'EN'), ('2', 'VI')]
    viettel = 'sending', _('Sending')
    mobifone = 'after_sent', _('After Sent')
    vinaphone = 'ok', _('OK')
    other = 'locked', _('Locked')
