import json
import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from django.db.models import Count, Q, F

from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
from avtutils.models import Template, PiplineConfiguration
import logging
import csv, io, os
from pathlib import Path
from django.core.management import call_command
from avtutils.task import start_worker, start_repeat_worker, get_all_task_progress
from django.utils.timezone import now
from sms.models import Sms, SmsStatus
from campaign.models import Campaign, CampaignStatus, CampaignWorker, CWorkerStatus
from ...models_utils import campaign_create_sms
from rest_framework.exceptions import ValidationError
from django.utils import timezone

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'update status campaign'

    def handle(self, *args, **options):
        logger.info('Bắt đầu chạy update status campagin...')

        try:
            while True:
                # update pending to running
                start = Campaign.objects.filter(status=CampaignStatus.pending, scheduled_at__lt=timezone.now()).update(
                    status=CampaignStatus.running)
                if start:
                    logger.info(f'WORKER-update_status_campaign_worker: start {start} new campaigns')

                pending_campaign_workers = CampaignWorker.objects.filter(status=CWorkerStatus.pending)
                for campaign_worker in pending_campaign_workers:
                    campaign = campaign_worker.campaign
                    campaign_create_sms(campaign)
                    campaign_worker.status = CWorkerStatus.running
                    campaign_worker.save(update_fields=['status'])

                retry_campaign_workers = CampaignWorker.objects.filter(status=CWorkerStatus.retry)
                for campaign_worker in retry_campaign_workers:
                    campaign = campaign_worker.campaign
                    # campaign_create_sms(campaign)
                    Sms.objects.filter(campaign=campaign).exclude(status=SmsStatus.sent).update(
                        status=SmsStatus.pending)
                    campaign_worker.status = CWorkerStatus.running
                    campaign_worker.save(update_fields=['status'])
                    campaign.status = CWorkerStatus.running
                    campaign.save(update_fields=['status'])

                # update running
                running_campaigns = Campaign.objects.filter(status=CampaignStatus.running).exclude(
                    campaign_worker__status=CampaignStatus.pending)
                done_campaigns = running_campaigns.exclude(sms_messages__status=SmsStatus.pending)
                done_campaigns.update(status=CampaignStatus.done)

                done_campaign_workers = CampaignWorker.objects.filter(campaign__in=done_campaigns).annotate(
                    total_sent=Count("campaign__sms_messages", filter=Q(campaign__sms_messages__status=SmsStatus.sent),
                                     distinct=True),
                    total_fail=Count("campaign__sms_messages",
                                     filter=Q(campaign__sms_messages__status=SmsStatus.failed),
                                     distinct=True),
                    total_sms=Count("campaign__sms_messages", distinct=True),
                )
                for campaign_worker in done_campaign_workers:
                    CampaignWorker.objects.filter(id=campaign_worker.id).update(
                        count_sent=campaign_worker.total_sent,
                        count_fail=campaign_worker.total_fail,
                        count_error=campaign_worker.total_sms - campaign_worker.total_sent - campaign_worker.total_fail
                    )

                # update wait timeout
                running_campaigns.annotate(
                    sending_sms=Count("sms_messages", filter=Q(sms_messages__status=SmsStatus.sending), distinct=True),
                ).filter(sending_sms__gt=2).update(status=CampaignStatus.wait_timeout)

                # process wait timeout
                wait_timeout_campaigns = Campaign.objects.filter(status=CampaignStatus.wait_timeout)
                wait_timeout_campaigns.exclude(sms_messages__status=SmsStatus.sending).update(
                    status=CampaignStatus.running)
                time.sleep(1)
        except Exception as e:
            logger.exception(e)
