from django.db.models.signals import post_save, pre_save
from .models import UploadFile
from .models_utils import hash_file
from django.dispatch import receiver

import logging

logger = logging.getLogger(__name__)


@receiver(pre_save, sender=UploadFile)
def pre_save_upload_file(sender, instance, **kwargs):
    if instance.pk is None and instance.hash:
        return
    if instance.file:
        instance.hash = hash_file(instance.file)

