import random
import uuid
from django.db import models
import requests
from campaign.models import Campaign
from sms.models import Sms, SmsStatus
from django.utils import timezone
from django.db import transaction
from inbox.models import Inbox
from django.http import JsonResponse
from rest_framework.exceptions import ValidationError
from dateutil import parser
import time
from datetime import date, timedelta
from conversation.models import Conversation
import logging
import pytz
from smsactivitylog.models import SmsActivityLog
import re
from .smslog import log_sms_activity, log_sms_error
from .models_enum import SenderStatus, SenderType
from apputils.telecom import normalize_phone, denormalize_phone, detect_carrier, count_sms
# need to move to other file
from .models_connect import get_messages, logactivity, get_threads, sender_check_balance

logger = logging.getLogger()


def check_balance(sender_phone):
    sender = Sender.objects.filter(phone_number=sender_phone).first()
    if not sender:
        raise ValidationError('Không tìm thấy thông tin người gửi')

    return sender_check_balance(sender_phone, sender.SMS_API_URL, sender.ip_address, sender.password)


class Sender(models.Model):
    name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20, unique=True)
    carrier = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    description = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True, db_index=True)
    balance = models.FloatField(default=0.0, help_text="Số dư hiện tại của sender")
    sender_type = models.CharField(max_length=20, choices=SenderType.choices, default=SenderType.http,
                                   help_text="Chọn loại Sender")

    # Chỉ có ở DCOM
    ip_address = models.CharField(max_length=255, blank=True, null=True)
    password = models.CharField(max_length=255, blank=True, null=True)

    # Chỉ có ở HTTP
    x_api_key = models.CharField(max_length=255, blank=True, null=True)

    # Dùng cho cả DCOM và HTTP
    SMS_API_URL = models.URLField(max_length=255, blank=True, null=True,
                                  default="http://127.0.0.1:8008", help_text="API URL cho gửi SMS")

    allow_internal = models.BooleanField(default=True, help_text="Cho phép gửi SMS nội mạng")
    allow_external = models.BooleanField(default=True, help_text="Cho phép gửi SMS ngoại mạng")
    auto_renew = models.BooleanField(default=False, help_text="Cho phép tự động gia hạn")
    switchboard = models.CharField(max_length=100, blank=True, null=True, help_text="Tổng đài sử dụng")
    switchboard_message = models.CharField(max_length=255, blank=True, null=True, help_text="Tin nhắn gửi tổng đài")

    promotion_package = models.CharField(max_length=100, blank=True, null=True, help_text="Gói khuyến mại đi kèm")
    promotion_duration = models.PositiveIntegerField(default=30, help_text="Thời gian khuyến mại (ngày)")
    promotion_add_internal_sms = models.PositiveIntegerField(default=0,
                                                             help_text="Số lượng SMS nội mạng được thêm khi gia hạn")
    promotion_add_external_sms = models.PositiveIntegerField(default=0,
                                                             help_text="Số lượng SMS ngoại mạng được thêm khi gia hạn")
    promotion_date = models.DateTimeField(blank=True, null=True, help_text="Ngày bắt đầu khuyến mại")
    promotion_time = models.TimeField(blank=True, null=True, help_text="Thời gian bắt đầu khuyến mại")
    promotion_internal_sms = models.PositiveIntegerField(default=0, help_text="Số lượng SMS nội mạng khuyến mại")
    promotion_external_sms = models.PositiveIntegerField(default=0, help_text="Số lượng SMS ngoại mạng khuyến mại")
    promotion_call_minutes = models.PositiveIntegerField(default=0, help_text="Số phút gọi khuyến mại")

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-updated_at"]

    def save(self, *args, **kwargs):
        if self.phone_number:
            self.phone_number = normalize_phone(self.phone_number)
            self.carrier = detect_carrier(self.phone_number)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.phone_number} ({self.get_sender_type_display()})"

    @property
    def status_label(self):
        return "Active" if self.is_active else "Inactive"

    # =====================
    # Public API
    # =====================
    def send_sms(self, to: str, message: str, campagin: Campaign = None, sms: Sms = None):
        """Send SMS and log the activity"""
        logger.debug(f"[SENDER] Bắt đầu gửi SMS từ {self.phone_number} tới {to}")

        try:
            pre_balance = None
            after_balance = None
            sms_log = None
            promotion_internal_sms = None
            promotion_external_sms = None
            if self.sender_type == "dcom":
                try:
                    pre_balance = check_balance(self.phone_number)["tkc_balance"]
                except Exception as e:
                    logger.debug(f"Lỗi khi kiểm tra số dư: {e}")
                    pre_balance = None

                result = self._send_sms_dcom(to, message, campagin, sms)
                promotion_internal_sms = self.promotion_internal_sms
                promotion_external_sms = self.promotion_external_sms
                sms_id = result['sms_id']
                logger.debug("sms_id:", sms_id)
                sms_log = Sms.objects.filter(id=sms_id).first()
                try:
                    resp = check_balance(self.phone_number)
                    self._read_sms_dcom(self.phone_number)
                    time.sleep(2)
                    after_balance = resp["tkc_balance"]
                    if detect_carrier(self.phone_number) in ['Mobifone', 'mobifone', 'MobiFone']:
                        promotion_sms = Inbox.objects.filter(phone="MobiFone",
                                                             received_phone=self.phone_number).order_by('-id').first()
                        content = promotion_sms.content if promotion_sms else ""

                        # Tìm số lượng SMS trong content
                        internal_match = re.search(r"SMS:\s*(\d+)", content)
                        external_match = re.search(r"SMS\s*LM:\s*(\d+)", content)

                        promotion_internal_sms = int(internal_match.group(1)) if internal_match else 0
                        promotion_external_sms = int(external_match.group(1)) if external_match else 0

                except Exception as e:
                    logger.debug(f"Lỗi khi kiểm tra số dư: {e}")
                    after_balance = None
                log = logactivity(self, sms_log.sender_phone, sms_log.phone_number, sms_log.message, sms_log.status,
                                  count_sms(sms_log.message), promotion_internal_sms, promotion_external_sms,
                                  pre_balance if pre_balance else None, after_balance if after_balance else None)
                logger.debug("pre_balance:", pre_balance)
                logger.debug("after_balance:", after_balance)
            elif self.sender_type == "http":
                result = self._send_sms_http(to, message, campagin, sms)
                sms_id = result['sms_id']
                logger.debug("sms_id:", sms_id)
                sms_log = Sms.objects.filter(id=sms_id).first()
                promotion_internal_sms = self.promotion_internal_sms
                promotion_external_sms = self.promotion_external_sms
                if detect_carrier(self.phone_number) in ['Mobifone', 'mobifone', 'MobiFone']:
                    try:
                        balance = self._send_sms_http('9199', 'kt all', campagin, sms)
                        time.sleep(2)
                        promotion_sms = Inbox.objects.filter(phone="MobiFone", received_phone=self.phone_number).first()
                        content = promotion_sms.content if promotion_sms else ""

                        # Tìm số lượng SMS trong content
                        internal_match = re.search(r"SMS:\s*(\d+)", content)
                        external_match = re.search(r"SMS\s*LM:\s*(\d+)", content)

                        promotion_internal_sms = int(internal_match.group(1)) if internal_match else 0
                        promotion_external_sms = int(external_match.group(1)) if external_match else 0
                    except Exception as e:
                        logger.debug(f"Lỗi khi lấy tin nhắn khuyến mại: {e}")
                log = logactivity(self, sms_log.sender_phone, sms_log.phone_number, sms_log.message, sms_log.status,
                                  count_sms(sms_log.message), promotion_internal_sms, promotion_external_sms,
                                  pre_balance if pre_balance else None, after_balance if after_balance else None)
            else:
                raise ValueError("Loại Sender không hợp lệ")

            # Refresh data từ database sau khi gửi SMS
            self.refresh_from_db()

            # Log kết quả gửi SMS
            log_sms_activity(
                sender_phone=self.phone_number,
                receiver_phone=to,
                message=message,
                status=result.get('status', 'unknown'),
                internal_sms_left=self.promotion_internal_sms,
                external_sms_left=self.promotion_external_sms,
                pre_balance=pre_balance if pre_balance else None,
                after_balance=after_balance if after_balance else None
            )

            return result

        except Exception as e:
            self.refresh_from_db()

            # Log lỗi nếu có
            log_sms_error(f"Error sending SMS: {str(e)}")

            log_sms_activity(
                sender_phone=self.phone_number,
                receiver_phone=to,
                message=message,
                status='error',
                internal_sms_left=self.promotion_internal_sms,
                external_sms_left=self.promotion_external_sms
            )
            log = SmsActivityLog.objects.create(
                sender=self,
                sender_phone=sms_log.sender_phone if sms_log else self.phone_number,
                receiver_phone=sms_log.phone_number if sms_log else to,
                message=sms_log.message if sms_log else message,
                status=sms_log.status if sms_log else "error",
                sms_count=count_sms(sms_log.message) if sms_log else 0,
                internal_sms_left=getattr(self, "promotion_internal_sms", None),
                external_sms_left=getattr(self, "promotion_external_sms", None),
                pre_balance=pre_balance,
                after_balance=after_balance,
            )
            raise

    def read_sms(self, received_phone=None):
        if self.sender_type == "dcom":
            return self._read_sms_dcom(received_phone)
        elif self.sender_type == "http":
            return self._read_sms_http(received_phone)
        else:
            raise ValueError("Loại Sender không hợp lệ")

    # def send_bulk_sms(self, numbers: list[str], message: str):
    #     if self.sender_type == "dcom":
    #         return self._send_bulk_sms_dcom(numbers, message)
    #     elif self.sender_type == "http":
    #         return self._send_bulk_sms_http(numbers, message)
    #     else:
    #         raise ValueError("Loại Sender không hợp lệ")

    # =====================
    # Dcom implementation
    # =====================
    def _send_sms_dcom(self, to: str, message: str, campaign: Campaign = None, sms: Sms = None):
        logger.debug(f"[DCOM] Gửi SMS tới {to}: {message} qua {self.SMS_API_URL} (IP={self.ip_address})")
        # Create SMS log entry

        if campaign:
            sms_log = Sms.objects.filter(
                campaign=campaign,  # cần truyền campaign từ ngoài vào
                phone_number=to
            ).first()

            if not sms_log:
                # fallback nếu vì lý do gì đó chưa có log (không nên xảy ra)
                logger.debug("Không tìm thấy log SMS, tạo mới...")
                sms_log = Sms.objects.create(
                    campaign=campaign,
                    phone_number=to,
                    sender_phone=self.phone_number,
                    message=message,
                    status='pending',
                    sent_at=None,
                    request_id=uuid.uuid4().hex
                )
            else:
                sms_log.message = message
                sms_log.status = "pending"
                sms_log.sent_at = None
                sms_log.save(update_fields=["message", "status", "sent_at"])
        else:
            if not sms:
                logger.debug("Không có campaign, nghĩa là send_single_sms => tạo log tạm thời...")
                sms_log = Sms.objects.create(
                    campaign=None,
                    phone_number=to,
                    sender_phone=self.phone_number,
                    message=message,
                    status='pending',
                    sent_at=None,
                    request_id=uuid.uuid4().hex
                )
            else:
                logger.debug("trường hợp retry sms..")
                sms_log = Sms.objects.filter(id=sms.id).first()
                sms_log.status = 'pending'
                sms_log.sent_at = None
                sms_log.created_at = timezone.now()
                sms_log.request_id = uuid.uuid4().hex
                sms_log.save(update_fields=['status', 'sent_at', 'created_at', 'request_id'])
                sms_log.refresh_from_db()

        if detect_carrier(self.phone_number) == detect_carrier(to) or len(to) < 5:
            if self.promotion_internal_sms < count_sms(message) or not self.allow_internal:
                logger.debug("Không đủ SMS nội mạng khuyến mại")
                sms_log.status = "precondition_failed"
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'success': False,
                    'sms_id': sms_log.id,
                    'status': "precondition_failed",
                    'phone': to,
                    'message': 'Gửi thất bại'
                }
        elif detect_carrier(self.phone_number) != detect_carrier(to):
            if self.promotion_external_sms < count_sms(message) or not self.allow_external:
                logger.debug("Không đủ SMS nội mạng khuyến mại")
                sms_log.status = "precondition_failed"
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'success': False,
                    'sms_id': sms_log.id,
                    'status': "precondition_failed",
                    'phone': to,
                    'message': 'Gửi thất bại'
                }
        if self.promotion_date.astimezone(timezone.utc) < timezone.now():
            logger.debug("Gói hết hạn")
            sms_log.status = "precondition_failed"
            sms_log.sent_at = timezone.now()
            sms_log.save(update_fields=["status", "sent_at"])
            return {
                'success': False,
                'sms_id': sms_log.id,
                'status': "precondition_failed",
                'phone': to,
                'message': 'Gửi thất bại'
            }

        try:
            sms_api_url = self.SMS_API_URL
            if "0.0.0.0" in sms_api_url:
                sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
            # logger.debug("sms_api_url:", sms_api_url)
            # logger.debug("ip_address", sender.ip_address)
            # logger.debug("phone:", normalized_phone)
            response = requests.post(
                f"{sms_api_url}/send-sms/",
                data={
                    'phone_number': to,
                    'message': message,
                    'ip_address': self.ip_address,
                    'password': self.password,
                    # 'request_id': str(sms_log.request_id),
                }
            )

            result = response.json()
            status_data = result.get("message", {})  # message chứa object kết quả

            if not status_data.get("success", False):
                sms_log.status = 'failed'
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'success': False,
                    'sms_id': sms_log.id,
                    'status': "failed",
                    'phone': to,
                    'message': 'Gửi thất bại'
                }

            sms_log.status = 'sent'
            sms_log.sent_at = timezone.now()
            sms_log.save(update_fields=["status", "sent_at"])

            total_sms = count_sms(message)
            if detect_carrier(self.phone_number) == detect_carrier(to):
                self.promotion_internal_sms = max(0, self.promotion_internal_sms - total_sms)
            else:
                self.promotion_external_sms = max(0, self.promotion_external_sms - total_sms)
            self.save()

            conv, _ = Conversation.objects.get_or_create(
                phone_sender=sms_log.sender_phone,
                sms_sender=normalize_phone(sms_log.phone_number)
            )

            conv.add_message(
                id_code=sms_log.id,
                content=sms_log.message,
                timestamp=sms_log.sent_at or sms_log.created_at,
                msg_type="outbound",
                status=sms_log.status,
                is_read=False
            )

            return {
                'success': True,
                'sms_id': sms_log.id,
                'status': "sent",
                'phone': to,
                'message': 'Gửi thành công'
            }

        except requests.RequestException as e:
            sms_log.status = 'failed'
            sms_log.sent_at = timezone.now()
            sms_log.save(update_fields=["status", "sent_at"])
            return {
                'success': False,
                'sms_id': sms_log.id,
                'status': "failed",
                'phone': to,
                'message': 'Gửi thất bại'
            }

    def _read_sms_dcom(self, received_phone=None):
        logger.debug(f"[DCOM] Đọc SMS từ SIM qua {self.SMS_API_URL} (IP={self.ip_address})")
        sms_api_url = self.SMS_API_URL
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
        logger.debug("sms_api_url:", sms_api_url)
        logger.debug("ip_address", self.ip_address)
        response = requests.post(
            f"{sms_api_url}/read-sms/",
            data={
                'ip_address': self.ip_address,
                'password': self.password,
            }
        )
        resp_json = response.json()
        messages = response.json().get('messages', [])
        # Bulk insert/update messages
        new_count = 0
        with transaction.atomic():
            for msg in messages:
                phone = msg.get('phone', '').strip()
                content = msg.get('content', '').strip()

                received_at = parser.isoparse(msg.get("date"))
                original_date = received_at  # Lưu lại ngày gốc từ DCOM
                # Nếu datetime không có timezone -> coi là giờ VN (Asia/Ho_Chi_Minh)
                if timezone.is_naive(received_at):
                    vn_tz = pytz.timezone("Asia/Ho_Chi_Minh")
                    received_at = vn_tz.localize(received_at)

                # Convert sang UTC
                received_at = received_at.astimezone(pytz.UTC)

                inbox = Inbox.objects.filter(phone=phone, content=content, received_at=received_at,
                                             received_phone=received_phone, original_date=original_date).first()

                created = False  # khởi tạo trước
                if not inbox:
                    inbox, created = Inbox.objects.get_or_create(
                        phone=phone, content=content, received_at=received_at,
                        received_phone=received_phone, original_date=original_date, )

                if created:
                    new_count += 1
                    conv, _ = Conversation.objects.get_or_create(
                        phone_sender=inbox.received_phone,
                        sms_sender=normalize_phone(inbox.phone)
                    )

                    conv.add_message(
                        content=inbox.content,
                        timestamp=inbox.received_at,
                        msg_type="inbound",
                        status=None,
                        is_read=False
                    )
        return JsonResponse({
            'message': f'Đã lưu {new_count} tin nhắn mới từ Python API'
        })

    # def _send_bulk_sms_dcom(self, numbers: list[str], message: str) -> dict:
    #     results = {}
    #     for num in numbers:
    #         results[num] = self._send_sms_dcom(num, message)
    #     return results

    # =====================
    # HTTP implementation
    # =====================
    def _send_sms_http(self, to: str, message: str, campaign: Campaign = None, sms: Sms = None):
        logger.debug(f"[HTTP] Gửi SMS tới {to}: {message} qua API {self.SMS_API_URL}")

        if campaign:
            sms_log = Sms.objects.filter(
                campaign=campaign,  # cần truyền campaign từ ngoài vào
                phone_number=to
            ).first()

            if not sms_log:
                # fallback nếu vì lý do gì đó chưa có log (không nên xảy ra)
                logger.debug("Không tìm thấy log SMS, tạo mới...")
                sms_log = Sms.objects.create(
                    campaign=campaign,
                    phone_number=to,
                    sender_phone=self.phone_number,
                    message=message,
                    status='pending',
                    sent_at=None,
                    request_id=uuid.uuid4().hex
                )
            else:
                sms_log.message = message
                sms_log.status = "pending"
                sms_log.sent_at = None
                sms_log.save(update_fields=["message", "status", "sent_at"])
        else:
            if not sms:
                logger.debug("Không có campaign, nghĩa là send_single_sms => tạo log tạm thời...")
                sms_log = Sms.objects.create(
                    campaign=None,
                    phone_number=to,
                    sender_phone=self.phone_number,
                    message=message,
                    status='pending',
                    sent_at=None,
                    request_id=uuid.uuid4().hex
                )
            else:
                logger.debug("trường hợp retry sms..")
                sms_log = Sms.objects.filter(id=sms.id).first()
                sms_log.status = 'pending'
                sms_log.sent_at = None
                sms_log.created_at = timezone.now()
                sms_log.request_id = uuid.uuid4().hex
                sms_log.save(update_fields=['status', 'sent_at', 'created_at', 'request_id'])
                sms_log.refresh_from_db()
        logger.debug("length of to_phone:", len(to))
        logger.debug("detect_carrier(self.phone_number):", detect_carrier(self.phone_number))
        logger.debug("detect_carrier(to):", detect_carrier(to))
        logger.debug("self.promotion_internal_sms: ", self.promotion_internal_sms)
        logger.debug("count_sms(message):", count_sms(message))
        if detect_carrier(self.phone_number) == detect_carrier(to) or len(to) < 5:
            if self.promotion_internal_sms < count_sms(message) or not self.allow_internal:
                logger.debug("Không đủ SMS nội mạng khuyến mại hoặc sai")
                sms_log.status = "precondition_failed"
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'status': sms_log.status,
                    'sms_id': sms_log.id,
                    'message': sms_log.message,
                    'phone_number': sms_log.phone_number,
                    'sender_phone': sms_log.sender_phone,
                    'sent_at': sms_log.sent_at.isoformat() if sms_log.sent_at else None,
                    'created_at': sms_log.created_at.isoformat(),
                    'request_id': str(sms_log.request_id)
                }
        elif detect_carrier(self.phone_number) != detect_carrier(to):
            if self.promotion_external_sms < count_sms(message) or not self.allow_external:
                logger.debug("Không đủ SMS ngoại mạng khuyến mại hoặc sai")
                sms_log.status = "precondition_failed"
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'status': sms_log.status,
                    'sms_id': sms_log.id,
                    'message': sms_log.message,
                    'phone_number': sms_log.phone_number,
                    'sender_phone': sms_log.sender_phone,
                    'sent_at': sms_log.sent_at.isoformat() if sms_log.sent_at else None,
                    'created_at': sms_log.created_at.isoformat(),
                    'request_id': str(sms_log.request_id)
                }

        if self.promotion_date.astimezone(timezone.utc) < timezone.now():
            logger.debug("Gói hết hạn")
            sms_log.status = "precondition_failed"
            sms_log.sent_at = timezone.now()
            sms_log.save(update_fields=["status", "sent_at"])
            return {
                'status': sms_log.status,
                'sms_id': sms_log.id,
                'message': sms_log.message,
                'phone_number': sms_log.phone_number,
                'sender_phone': sms_log.sender_phone,
                'sent_at': sms_log.sent_at.isoformat() if sms_log.sent_at else None,
                'created_at': sms_log.created_at.isoformat(),
                'request_id': str(sms_log.request_id)
            }

        try:
            sms_api_url = self.SMS_API_URL
            if "0.0.0.0" in sms_api_url:
                sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")

            response = requests.post(
                f"{sms_api_url}/v1/messages/send/",
                json={
                    "content": message,
                    "encrypted": False,
                    'request_id': str(sms_log.request_id),
                    "from": denormalize_phone(self.phone_number),
                    "to": denormalize_phone(to),
                },
                headers={
                    "X-API-Key": self.x_api_key,
                    "Content-Type": "application/json"
                },
                timeout=15
            )

            result = response.json()
            data = result.get("data", {})
            logger.debug("result:", result)
            # cập nhật log theo phản hồi của API
            if response.status_code != 200 or result.get("status") != "success":
                logger.debug("Gửi SMS thất bại qua API HTTP:", result.get("message"))
                sms_log.status = "failed"
                sms_log.sent_at = timezone.now()
                sms_log.save(update_fields=["status", "sent_at"])
                return {
                    'status': sms_log.status,
                    'sms_id': sms_log.id,
                    'message': sms_log.message,
                    'phone_number': sms_log.phone_number,
                    'sender_phone': sms_log.sender_phone,
                    'sent_at': sms_log.sent_at.isoformat() if sms_log.sent_at else None,
                    'created_at': sms_log.created_at.isoformat(),
                    'request_id': str(sms_log.request_id)
                }

            # trừ tiền ở đây luôn
            total_sms = count_sms(message)
            if detect_carrier(self.phone_number) == detect_carrier(to):
                self.promotion_internal_sms = max(0, self.promotion_internal_sms - total_sms)
            else:
                self.promotion_external_sms = max(0, self.promotion_external_sms - total_sms)
            self.save()

            # kiểm tra status luôn
            expire_time = timezone.now() + timedelta(seconds=30 + random.randint(0, 15))
            while True:
                logger.debug("sđt đang check status:", sms_log.phone_number)
                logger.debug("sms id đang check:", sms_log.id)
                cur_sms = Sms.objects.filter(id=sms_log.id).first()
                logger.debug("cur_sms:", cur_sms)
                api_status = cur_sms.status if cur_sms.status else None
                sent_at_val = cur_sms.sent_at if cur_sms.sent_at else None
                logger.debug(f"Polled status: {api_status}, sent_at: {sent_at_val}")
                if api_status in ["sent", "failed", "timeout"]:
                    cur_sms.status = api_status
                    if sent_at_val:
                        cur_sms.sent_at = sent_at_val
                    else:
                        cur_sms.sent_at = timezone.now()
                    cur_sms.save(update_fields=["status", "sent_at"])
                    break
                elif api_status == "error":
                    cur_sms.status = "failed"
                    cur_sms.sent_at = timezone.now()
                    cur_sms.save(update_fields=["status", "sent_at"])
                    break
                else:
                    time.sleep(2)  # chờ 2 giây rồi kiểm tra lại
                if timezone.now() > expire_time:
                    cur_sms.status = SmsStatus.timeout
                    cur_sms.save(update_fields=['status'])
                    break

            cur_sms = Sms.objects.filter(id=sms_log.id).first()

            conv, _ = Conversation.objects.get_or_create(
                phone_sender=cur_sms.sender_phone,
                sms_sender=normalize_phone(cur_sms.phone_number)
            )

            conv.add_message(
                content=cur_sms.message,
                id_code=cur_sms.id,
                timestamp=cur_sms.sent_at or cur_sms.created_at,
                msg_type="outbound",
                status=cur_sms.status,
                is_read=False
            )

            return {
                'status': cur_sms.status,
                'sms_id': sms_log.id,
                'message': cur_sms.message,
                'phone_number': cur_sms.phone_number,
                'sender_phone': cur_sms.sender_phone,
                'sent_at': cur_sms.sent_at.isoformat() if cur_sms.sent_at else None,
                'created_at': cur_sms.created_at.isoformat(),
                'request_id': str(cur_sms.request_id)
            }

        except requests.RequestException as e:
            logger.debug("gặp exception:", e)
            sms_log.status = "failed"
            sms_log.sent_at = timezone.now()
            sms_log.save(update_fields=["status", "sent_at"])
            return {
                'status': sms_log.status,
                'sms_id': sms_log.id,
                'message': sms_log.message,
                'phone_number': sms_log.phone_number,
                'sender_phone': sms_log.sender_phone,
                'sent_at': sms_log.sent_at.isoformat() if sms_log.sent_at else None,
                'created_at': sms_log.created_at.isoformat(),
                'request_id': str(sms_log.request_id)
            }

    def _read_sms_http(self, received_phone=None):
        logger.debug(f"[HTTP] Đọc SMS qua API {self.SMS_API_URL}")
        sms_api_url = self.SMS_API_URL
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
        logger.debug("sms_api_url:", sms_api_url)

        headers = {"x-api-Key": self.x_api_key, }

        threads = get_threads(sms_api_url, headers, denormalize_phone(self.phone_number))
        all_received = []

        for thread in threads:
            contact = thread.get("contact")
            owner = thread.get("owner")

            logger.debug(f"\n🔍 Lấy tin nhắn với {contact}:")
            messages = get_messages(sms_api_url, headers, denormalize_phone(owner), denormalize_phone(contact))
            logger.debug("checked")
            # lọc theo status = received
            received_msgs = [m for m in messages if m.get("status") == "received"]

            for msg in received_msgs:
                logger.debug(f"- {msg['created_at']} | {msg['content']}")

            all_received.extend(received_msgs)
            logger.debug("checked2")
        # Lưu xuống DB (Inbox), giống như _read_sms_dcom
        new_count = 0
        with transaction.atomic():
            for msg in all_received:
                phone = msg.get("contact", "").strip()  # số contact (người gửi)
                content = msg.get("content", "").strip()

                # lấy received_at, fallback về created_at
                raw_received_at = msg.get("received_at") or msg.get("created_at")

                if raw_received_at:
                    received_at = parser.isoparse(raw_received_at)
                    if timezone.is_naive(received_at):
                        received_at = timezone.make_aware(received_at)
                else:
                    received_at = timezone.now()
                created = False  # khởi tạo trước
                inbox, created = Inbox.objects.get_or_create(
                    phone=phone,
                    content=content,
                    received_at=received_at,
                    received_phone=received_phone,
                )

                if created:
                    new_count += 1
                    conv, _ = Conversation.objects.get_or_create(
                        phone_sender=inbox.received_phone,
                        sms_sender=normalize_phone(inbox.phone)
                    )

                    conv.add_message(
                        content=inbox.content,
                        timestamp=inbox.received_at,
                        msg_type="inbound",
                        status=None,
                        is_read=False
                    )
        logger.debug("checked3")
        logger.debug("Đã lưu số tin nhắn:", new_count)
        return JsonResponse({
            "message": f"Đã lưu {new_count} tin nhắn mới từ Python API",
            "status": "success",
            "data": all_received
        }, safe=True)

    # def _send_bulk_sms_http(self, numbers: list[str], message: str) -> dict:
    #     results = {}
    #     for num in numbers:
    #         results[num] = self._send_sms_http(num, message)
    #     return results


class Promotion(models.Model):
    """Khuyến mại đi kèm mỗi Sender"""
    sender = models.OneToOneField(Sender, on_delete=models.CASCADE, related_name="promotion")
    internal_sms = models.PositiveIntegerField(default=0, help_text="Số lượng SMS nội mạng")
    external_sms = models.PositiveIntegerField(default=0, help_text="Số lượng SMS ngoại mạng")
    call_minutes = models.PositiveIntegerField(default=0, help_text="Số phút gọi")

    def __str__(self):
        return f"Promotion of {self.sender.name}: {self.internal_sms} internal, {self.external_sms} external, {self.call_minutes} minutes"


class SenderWorker(models.Model):
    """Khuyến mại đi kèm mỗi Sender"""
    sender = models.OneToOneField(Sender, on_delete=models.RESTRICT, related_name="sender_worker", db_index=True)
    status = models.CharField(max_length=20, choices=SenderStatus.choices, default=SenderStatus.ok,
                              db_index=True)
    locked_util = models.DateTimeField(auto_now_add=True, db_index=True)

    working_time_start = models.TimeField(db_index=True, default='07:00')
    working_time_end = models.TimeField(db_index=True, default='22:00')

    sms_until_spam = models.IntegerField(default=20, db_index=True)
    daily_sms_to_spam = models.IntegerField(default=40, db_index=True)
    sms_avoid_spam_wait = models.IntegerField(default=7200, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    def is_looked(self):
        now = timezone.now()
        if self.locked_util > timezone.now():
            return True
        now_time = now.time()  # datetime.time object
        return not (self.working_time_start < now_time < self.working_time_end)

    def __str__(self):
        return f"Status of {self.sender.name}: {self.status} locking?{self.is_looked()}"


class SenderReport(models.Model):
    sender = models.ForeignKey(Sender, on_delete=models.RESTRICT, related_name="report", db_index=True)
    date = models.DateField(default=date.today, blank=True, null=True, db_index=True)

    count_sent = models.IntegerField(default=0, db_index=True)
    count_fail = models.IntegerField(default=0, db_index=True)
    count_total = models.IntegerField(default=0, db_index=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ['-date']
