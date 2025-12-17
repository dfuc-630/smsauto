
import time
from django.core.management.base import BaseCommand, no_translations
from datetime import timedelta, timezone, date
import logging
from senders.models import Sender, SenderReport
from senders.models_connect import check_sms_status
from sms.models import Sms, SmsStatus
from django.utils import timezone
from django.db.models import F

from apputils.telecom import detect_carrier, count_sms

logger = logging.getLogger(__name__)


def http_sms_check_pending_sms(sender):
    # sms_logs = Sms.objects.filter(status__in=[SmsStatus.pending, SmsStatus.timeout]).order_by("created_at")
    sms_logs = Sms.objects.filter(status=SmsStatus.sending, sender_phone=sender.phone_number)

    if not sms_logs.exists():
        # logger.info('WORKER-update_status_sms_worker: Không có sms nào cần cập nhật status.')
        return True

    for sms in sms_logs.iterator(chunk_size=100):
        # sms.refresh_from_db()
        if sms.status == SmsStatus.sending:
            if not sms.sent_at:
                sms.sent_at = timezone.now()
                sms.save(update_fields=['sent_at'])
            elif sms.sent_at and sms.sent_at + timedelta(hours=1) < timezone.now():
                sms.status = SmsStatus.timeout
                sms.save(update_fields=['status'])
                continue

        try:
            # logger.info(f'WORKER-update_status_sms_worker: Đang cập nhật status sms cho sms id {sms.id}...')

            api_status, sent_at_val = check_sms_status(sms, sender.SMS_API_URL, sms.phone_number, sender.x_api_key,
                                                       timeout_seconds=30)
            # ----  Cập nhật DB theo kết quả cuối ----
            if api_status == "failed" or api_status == "expired":
                sms.status = SmsStatus.failed
                sms.sent_at = timezone.now()
                sms.save(update_fields=["status", "sent_at"])

                SenderReport.objects.filter(sender=sender, date=date.today()).update(count_fail=F('count_fail') + 1)

                # Hoàn tiền nếu failed
                total_sms = count_sms(sms.message)
                if detect_carrier(sender.phone_number) == detect_carrier(sms.phone_number):
                    sender.promotion_internal_sms = sender.promotion_internal_sms + total_sms
                else:
                    sender.promotion_external_sms = sender.promotion_external_sms + total_sms
                sender.save()
            elif api_status == "pending" or api_status == "scheduled":
                pass
            elif api_status in ["sent", "delivered"]:
                sms.status = SmsStatus.sent
                sms.sent_at = sent_at_val
                sms.save(update_fields=["status", "sent_at"])
                SenderReport.objects.filter(sender=sender, date=date.today()).update(count_sent=F('count_sent') + 1)
        except Exception as e:
            logger.exception(e)
            continue
    return False


def check_pending_sms():
    active_senders = Sender.objects.filter(is_active=True)
    for sender in active_senders:
        if sender.sender_type == 'http':
            http_sms_check_pending_sms(sender)
        else:
            pass

    return True


class Command(BaseCommand):
    help = 'update status sms'

    def handle(self, *args, **options):
        logger.info('WORKER-update_status_sms_worker: Bắt đầu chạy update status sms...')

        try:
            while True:
                if check_pending_sms():
                    continue
                time.sleep(1)
        except Exception as e:
            logger.exception(e)
