from django.db import models
from django.utils.translation import gettext_lazy as _


class Language(models.TextChoices):
    # [('1', 'EN'), ('2', 'VI')]
    eng = '1', _('EN')
    vi = '2', _('VI')
