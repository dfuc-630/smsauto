# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Campaign, CampaignWorker


@receiver(post_save, sender=Campaign)
def create_campaign_worker(sender, instance, created, **kwargs):
    if created:
        CampaignWorker.objects.create(campaign=instance)
