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
from inbox.models import Inbox
import re

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Chạy deactive employee'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Bắt đầu chạy check sender...'))

        try:
            while True:
                senders = Sender.objects.filter(is_active=True)
                for sender in senders:
                    if not sender.auto_renew: continue
                    try:
                        self.stdout.write(self.style.SUCCESS(f'Đang gia hạn gói cho sender {sender.phone_number}...'))
                        today = now().date()
                        print("Today:", today)
                        if sender.promotion_date and sender.promotion_date <= today:
                            result = sender.send_sms(to = sender.switchboard, message = sender.switchboard_message)
                            print("Result from sending to switchboard:", result)
                            if result["status"] == "sent":
                                sender.promotion_date = sender.promotion_date + timedelta(days=sender.promotion_duration)
                                sender.promotion_internal_sms += sender.promotion_add_internal_sms
                                sender.promotion_external_sms += sender.promotion_add_external_sms
                                sender.save()
                                self.stdout.write(self.style.SUCCESS(f'Gửi tin nhắn gia hạn thành công cho sender {sender.phone_number}'))
                            else:
                                self.stdout.write(self.style.ERROR(f'Gửi tin nhắn gia hạn thất bại cho sender {sender.phone_number} thử lại: {result.get("error", "Unknown error")}'))
                                result = sender.send_sms(to = sender.switchboard, message = sender.switchboard_message)
                                print("Result from sending to switchboard try 2:", result)
                                if result["status"] == "sent":
                                    sender.promotion_date = sender.promotion_date + timedelta(days=sender.promotion_duration)
                                    sender.promotion_internal_sms += sender.promotion_add_internal_sms
                                    sender.promotion_external_sms += sender.promotion_add_external_sms
                                    sender.save()
                                    self.stdout.write(self.style.SUCCESS(f'Gửi tin nhắn gia hạn lần 2 thành công cho sender {sender.phone_number}'))
                                else:
                                    self.stdout.write(self.style.ERROR(f'Gửi tin nhắn gia hạn lần 2 thất bại cho sender {sender.phone_number} thử lại sau: {result.get("error", "Unknown error")}'))
                                    continue
                    except Exception as e:
                        logger.error(f'Lỗi khi gia hạn gói cho sender {sender.phone_number}: {str(e)}')
                        self.stdout.write(self.style.ERROR(f'Lỗi khi gia hạn gói cho sender {sender.phone_number}: {str(e)}'))
                        continue
                time.sleep(86400)  # giữ cho scheduler tiếp tục chạy 1 ngày
        except KeyboardInterrupt:
            self.stdout.write(self.style.WARNING('Đã nhận tín hiệu dừng, đang dừng ...'))
        except Exception as e:
            logger.error(f'Lỗi không mong muốn: {str(e)}')
            self.stdout.write(self.style.ERROR(f'Lỗi: {str(e)}'))