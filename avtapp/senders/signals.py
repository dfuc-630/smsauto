# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Sender, SenderWorker


@receiver(post_save, sender=Sender)
def create_campaign_worker(sender, instance, created, **kwargs):
    if created:
        SenderWorker.objects.create(sender=instance)
