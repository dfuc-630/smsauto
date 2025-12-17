import random
import time, re
from datetime import timedelta
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
import logging
from django.utils import timezone
from senders.models import Sender
from inbox.models import Inbox
from apputils.telecom import TeleCarrier
from ...models_uitls import sender_do_send_message, create_sender_report, sender_check_balance

logger = logging.getLogger(__name__)


def viettel_check_promotion(sender):
    try:
        now = timezone.now()
        response = sender_do_send_message(sender, '191', 'kttk')
        # print("Response from sender:", response)
        time.sleep(10)  # chờ 10 giây để đảm bảo tin nhắn đã được xử lý và có thể nhận trong inbox
        sender.read_sms(sender.phone_number)
        time.sleep(5)
        data = Inbox.objects.filter(phone='191', received_phone=sender.phone_number, created_at__gt=now).first()
        logger.info("Data from inbox:", data)
        if data and "Quý khách không sử dụng gói data" in data.content:
            logger.info("Sender không sử dụng gói data")
            sender.promotion_internal_sms = 0
            sender.promotion_external_sms = 0
            sender.promotion_call_minutes = 0
            sender.save()
        elif data and "Luu luong con lai cua Quy khach la" in data.content:
            logger.info("Sender sử dụng gói data")
            sender.promotion_internal_sms = 1000000
            sender.promotion_external_sms = 0
            sender.promotion_call_minutes = 10
            sender.save()
    except Exception as e:
        logger.error(f'Lỗi khi cập nhật inbox cho sender {sender.phone_number}: {str(e)}')


def mobifone_check_promotion(sender):
    try:
        now = timezone.now()
        response = sender_check_balance(sender.phone_number)
        if response and response.get('tkc_balance') and sender.balance != response["tkc_balance"]:
            sender.balance = response["tkc_balance"]
            sender.save(update_fields=['tkc_balance'])
        data = Inbox.objects.filter(phone='MobiFone', received_phone=sender.phone_number, created_at__gt=now).first()
        '''Thong tin Tai khoan Khuyen mai: SMS: 27, HSD:03-12-2025 SMS LM: 60, HSD:03-12-2025'''
        if data and data.startswith('Thong tin Tai khoan Khuyen mai:'):
            pattern = r'SMS:\s*(?<internal_sms>\d+),\s*HSD:\s*(?<promotion_date>[\d-]+)\s*SMS LM:\s*(?<external_sms>\d+)'
            match = re.search(pattern, data)
            if match:
                sender.promotion_internal_sms = match.group('internal_sms')
                sender.promotion_external_sms = match.group('external_sms')
                # sender.promotion_call_minutes = match.group('internal_sms')
                # sender.promotion_date = match.group('promotion_date')
                sender.save(update_fields=['promotion_internal_sms', 'promotion_external_sms'])
    except Exception as e:
        logger.error(f'Lỗi khi cập nhật inbox cho sender {sender.phone_number}: {str(e)}')


def check_promotion(sender):
    try:
        sender_carrier = f'{sender.carrier}'.lower()
        if sender_carrier == TeleCarrier.viettel:
            return viettel_check_promotion(sender)
        elif sender_carrier == TeleCarrier.mobifone:
            return mobifone_check_promotion(sender)
        else:
            logger.warn("WORKER-check_promotion: Chưa viết logic cho sender")
    except Exception as ex:
        logger.exception(ex)
    return False


class Command(BaseCommand):
    def handle(self, *args, **options):
        try:
            next_promotion_check = timezone.now()
            while True:
                senders = Sender.objects.filter(is_active=True)
                for sender in senders:
                    create_sender_report(sender)
                if next_promotion_check < timezone.now():
                    next_promotion_check = timezone.now() + timedelta(seconds=3600 + random.randint(0, 3600))
                    for sender in senders:
                        check_promotion(sender)
                time.sleep(1)  # giữ cho scheduler tiếp tục chạy
        except Exception as e:
            logger.exception(e)
