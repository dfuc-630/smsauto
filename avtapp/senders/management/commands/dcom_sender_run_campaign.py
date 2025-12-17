import json
import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta
from django.contrib.auth.models import Permission, Group, ContentType
from avtutils.models import Template, PiplineConfiguration
from django.utils import timezone
from ...models_uitls import sender_run_campaign
from ...models import Sender, SenderType, SenderWorker, SenderStatus

import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):

    def handle(self, *args, **options):
        while True:
            try:

                sent_ok_sender = SenderWorker.objects.filter(
                    sender__sender_type=SenderType.http,
                    status=SenderStatus.after_sent, locked_util__lt=timezone.now()).update(status=SenderStatus.ok)

                locking_sender = SenderWorker.objects.filter(
                    sender__promotion_date__lt=timezone.now(), status=SenderStatus.ok
                ).update(status=SenderStatus.locked)  # lock sender

                unlock_sender = SenderWorker.objects.filter(
                    sender__promotion_date__gt=timezone.now(), status=SenderStatus.locked
                ).update(status=SenderStatus.ok)  # lock sender

                senders = Sender.objects.filter(
                    sender_type=SenderType.dcom, is_active=True,
                    sender_worker__status=SenderStatus.ok,
                    sender_worker__locked_util__lt=timezone.now())
                for sender in senders:
                    try:
                        sender_run_campaign(sender)
                    except Exception as e:
                        raise e
                logger.debug(
                    f'WORKER-http_sender_run_campaign: sent_ok_sender-{sent_ok_sender}, locking_sender-{locking_sender}, unlock_sender-{unlock_sender}')
                time.sleep(1)  # giữ cho scheduler tiếp tục chạy
            except Exception as e:
                logger.exception(e)
