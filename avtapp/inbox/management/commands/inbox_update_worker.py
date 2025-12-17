import json
import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
from avtutils.models import Template, PiplineConfiguration
import logging
import csv, io, os
from pathlib import Path
from django.core.management import call_command
from avtutils.task import start_worker, start_repeat_worker, get_all_task_progress
from django.utils.timezone import now
from senders.models import Sender

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Chạy deactive employee'
    log_prefix = 'WORKER-inbox_update_worker'

    def handle(self, *args, **options):
        logger.info(f'{self.log_prefix}: Bắt đầu chạy update inbox...')
        # self.stdout.write(self.style.SUCCESS('Bắt đầu chạy update inbox...'))

        try:
            while True:
                senders = Sender.objects.filter(is_active=True)
                for sender in senders:
                    try:
                        # self.stdout.write(
                        #     self.style.SUCCESS(f'Đang cập nhật inbox cho sender {sender.phone_number}...'))
                        sender.read_sms(sender.phone_number)
                    except Exception as e:
                        logger.error(f'{self.log_prefix}: sender {sender.phone_number}| {str(e)}')
                        # self.stdout.write(
                        #     self.style.ERROR(f'Lỗi khi cập nhật inbox cho sender {sender.phone_number}: {str(e)}'))
                        continue
                time.sleep(2)  # giữ cho scheduler tiếp tục chạy
        # except KeyboardInterrupt:
        #     self.stdout.write(self.style.WARNING('Đã nhận tín hiệu dừng, đang dừng ...'))
        except Exception as e:
            logger.exception(e)
            # logger.error(f'Lỗi không mong muốn: {str(e)}')
            # self.stdout.write(self.style.ERROR(f'Lỗi: {str(e)}'))
