from django.db import models
from django.utils.translation import gettext_lazy as _


class CustomerField(models.TextChoices):
    # [('1', 'EN'), ('2', 'VI')]
    property = 'property', _('Property')
    title = 'title', _('Title')
    resident_role = 'resident_role', _('Resident Role')
    name = 'name', _('Full name')
    phone = 'phone', _('Phone')
    email = 'email', _('Email')
