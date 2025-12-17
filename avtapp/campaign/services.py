# services.py
import csv
import pandas as pd
import requests
import re
import threading
import time
from io import StringIO, BytesIO
from django.conf import settings
from django.utils import timezone
from .models import Campaign
from rest_framework.exceptions import ValidationError
import logging
from sms.models import Sms
from senders.models import Sender, logactivity
import uuid
import ast
from apputils.telecom import detect_carrier, normalize_phone, count_sms

logger = logging.getLogger(__name__)
from contact.models import Contact


class CampaignService:
    @staticmethod
    def normalize_phone(phone: str) -> str:
        """Normalize phone number"""
        phone = phone.strip()

        if re.match(r'^0\d{9}$', phone):
            return phone

        if re.match(r'^\d{9}$', phone):
            return '0' + phone

        return phone

    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        if len(phone) < 5:
            return True
        """Validate phone number"""
        return bool(re.match(r'^(0?\d{9})$', phone))

    @staticmethod
    def parse_file(file) -> list:
        """Parse uploaded file (CSV or Excel) and extract phone numbers"""
        phones = []

        if file.name.endswith('.csv'):
            phones = CampaignService._parse_csv(file)
        elif file.name.endswith(('.xlsx', '.xls')):
            phones = CampaignService._parse_excel(file)
        else:
            raise ValidationError("Unsupported file type")

        return phones

    @staticmethod
    def _parse_csv(file) -> list:
        """Parse CSV file"""
        phones = []

        try:
            # Read file content
            content = file.read().decode('utf-8')
            csv_reader = csv.DictReader(StringIO(content))

            for row in csv_reader:
                # Normalize keys to lowercase
                normalized_row = {k.strip().lower(): v for k, v in row.items()}

                phone = normalized_row.get('phone') or normalized_row.get('sdt')
                if phone:
                    phones.append(CampaignService.normalize_phone(str(phone)))
                else:
                    logger.warning(f"Không tìm thấy số trong dòng CSV: {row}")

        except Exception as e:
            raise ValidationError(f"Error parsing CSV file: {str(e)}")

        return phones

    @staticmethod
    def _parse_excel(file) -> list:
        """Parse Excel file"""
        phones = []

        try:
            df = pd.read_excel(BytesIO(file.read()))

            # Find phone column
            phone_col = None
            for col in df.columns:
                if col.lower().strip() in ['phone', 'sdt']:
                    phone_col = col
                    break

            if phone_col is None:
                raise ValidationError("Không tìm thấy cột 'phone' hoặc 'sdt' trong file Excel")

            for _, row in df.iterrows():
                phone = row[phone_col]
                if pd.notna(phone):
                    phones.append(CampaignService.normalize_phone(str(phone)))

        except Exception as e:
            raise ValidationError(f"Error parsing Excel file: {str(e)}")

        return phones

    @staticmethod
    def upload_file_to_cdn(file, name: str):
        """Upload file lên CDN và trả về download_url"""
        url = "https://staging-home.cdn01.avtvn.com/api/files/"

        # Reset con trỏ file về đầu (nếu không sẽ bị empty)
        file.seek(0)

        files = {
            "file": (file.name, file, file.content_type or "application/octet-stream")
        }
        data = {"name": name}

        resp = requests.post(url, files=files, data=data)

        if not resp.ok:
            return ValidationError(f"Lỗi upload file: {resp.text}")

        resp_json = resp.json()
        download_url = resp_json.get("download_url")
        if not download_url:
            return ValidationError(f"Upload thành công nhưng không thấy download_url: {resp_json}")

        return download_url

    @staticmethod
    def create_campaign_with_file(campaign_data, file=None):
        """Create campaign and optionally parse file for phone numbers"""
        if file:
            file2 = file
            raw_phones = CampaignService.parse_file(file)
            logger.debug('raw_phones:', raw_phones)
            phone_numbers = [CampaignService.normalize_phone(p) for p in raw_phones]

            if not phone_numbers:
                raise ValidationError('Không có số điện thoại hợp lệ trong file')
            logger.debug('phone_numbers:', phone_numbers)

            campaign_data['phone_numbers'] = phone_numbers
            download_url = CampaignService.upload_file_to_cdn(file2, file2.name)
            campaign_data['upload_file_url'] = download_url
            logger.debug('download_url:', download_url)

        # Set status based on scheduled_at
        if campaign_data.get('scheduled_at'):
            campaign_data['status'] = 'pending'
        else:
            campaign_data['status'] = 'running'

        campaign = Campaign.objects.create(**campaign_data)
        # drop to worker

        # Create SMS logs
        # sms_logs = []
        # for phone in campaign.phone_numbers:
        #     contact = Contact.objects.filter(phone=phone).first()
        #     if not contact:
        #         logger.debug("Không tìm thấy contact phù hợp cho: ", phone)
        #         # continue
        #     name = contact.name if contact else "Quý Khách"
        #     short_name = contact.short_name if contact else "Quý Khách"
        #     apartment_code = contact.apartment_code if contact else ""
        #     logger.debug(
        #         f"Contact: {contact}, Name: {name}, Short Name: {short_name}, Apartment Code: {apartment_code}")

        #     # Sử dụng format để thay thế biến trong message
        #     message_text = campaign.message.format(
        #         fullname=name,
        #         name=short_name,
        #         phone=phone,
        #         apartment_code=apartment_code
        #     )
        #     if contact:
        #         contact.message = message_text
        #         contact.save(update_fields=["message"])

        #     sms_logs.append(Sms(
        #         campaign=campaign,
        #         phone_number=phone,
        #         sender_phone=campaign.sender_phone,
        #         message=message_text,
        #         status='pending',
        #         sent_at=None,
        #         request_id=uuid.uuid4().hex
        #     ))

        # Sms.objects.bulk_create(sms_logs)

        # # Handle sending
        # logger.debug('campaign_data in create:', campaign_data)
        # if not campaign_data.get('scheduled_at'):
        #     # Send immediately in background
        #     threading.Thread(target=CampaignService._send_campaign, args=(campaign.id,)).start()
        # else:
        #     # Schedule sending
        #     delay = (campaign.scheduled_at - timezone.now()).total_seconds()
        #     if delay > 0:
        #         threading.Timer(delay, CampaignService._send_campaign, args=(campaign.id,)).start()

        cur_campaign = Campaign.objects.filter(id=campaign.id).first()
        return cur_campaign

    @staticmethod
    def _send_campaign(campaign_id):
        """Send SMS campaign"""
        try:
            logger.debug("Starting campaign:", campaign_id)
            campaign = Campaign.objects.filter(id=campaign_id).first()
            logger.debug("campaign in send:", campaign)
            campaign.status = 'running'
            campaign.save()

            sender = Sender.objects.filter(phone_number=campaign.sender_phone).first()
            if not sender:
                raise Exception('Không tìm thấy sender phù hợp')

            failed_count = 0

            consecutive_timeout = False
            for phone in campaign.phone_numbers:
                logger.debug("campaign đang chạy đến số:", phone)
                cur_campaign = Campaign.objects.filter(id=campaign_id).first()
                if cur_campaign.cancelled == True:
                    logger.debug("Campaign đã bị hủy, dừng gửi SMS.")
                    cur_campaign.status = 'failed'
                    cur_campaign.cancelled = True
                    cur_campaign.save(update_fields=['status', 'cancelled'])

                    sms_log = Sms.objects.filter(
                        campaign=cur_campaign,
                        phone_number=phone
                    ).first()

                    if sms_log:
                        sms_log.status = 'failed'
                        sms_log.sent_at = timezone.now()
                        sms_log.save()
                        sms_log.refresh_from_db()

                        log = logactivity(
                            sender,
                            sms_log.sender_phone,
                            sms_log.phone_number,
                            sms_log.message,
                            sms_log.status,
                            count_sms(sms_log.message),
                            sender.promotion_internal_sms,
                            sender.promotion_external_sms
                        )
                        failed_count += 1
                    continue

                logger.debug("detect_carrier(phone):", detect_carrier(phone))
                logger.debug("cur_campaign.allowed_carrier:", cur_campaign.allowed_carrier)

                allowed_carriers = ast.literal_eval(cur_campaign.allowed_carrier)  # convert từ string → list
                allowed_carriers = [c.strip().lower() for c in allowed_carriers]  # chuẩn hóa
                carrier = detect_carrier(phone).strip().lower()
                logger.debug("allowed_carriers:", allowed_carriers)
                logger.debug("carrier:", carrier)

                if not CampaignService.is_valid_phone(phone) or carrier not in allowed_carriers:
                    sms_log = Sms.objects.filter(
                        campaign=cur_campaign,
                        phone_number=phone
                    ).first()

                    if sms_log:
                        sms_log.status = 'precondition_failed'
                        sms_log.sent_at = timezone.now()
                        sms_log.save()
                        sms_log.refresh_from_db()
                        log = logactivity(
                            sender,
                            sms_log.sender_phone,
                            sms_log.phone_number,
                            sms_log.message,
                            sms_log.status,
                            count_sms(sms_log.message),
                            sender.promotion_internal_sms,
                            sender.promotion_external_sms
                        )
                        failed_count += 1
                    continue
                try:
                    # Find contact
                    contact = Contact.objects.filter(phone=phone).first()
                    logger.debug("contact in send campaign:", contact)

                    # Kiểm tra rule nội/ngoại mạng
                    logger.debug("kiểm tra có đúng config nội ngoại mạng...")
                    if (len(phone) >= 5 and not sender.allow_internal and detect_carrier(
                            normalize_phone(sender.phone_number)) == detect_carrier(normalize_phone(phone))) or \
                            (not sender.allow_external and detect_carrier(
                                normalize_phone(sender.phone_number)) != detect_carrier(normalize_phone(phone))):

                        logger.debug("carrier of sender", detect_carrier(normalize_phone(sender.phone_number)))
                        logger.debug("carrier of contact", detect_carrier(normalize_phone(phone)))

                        sms_log = Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).first()

                        if sms_log:
                            sms_log.status = 'precondition_failed'
                            sms_log.sent_at = timezone.now()
                            sms_log.save()
                            sms_log.refresh_from_db()
                            log = logactivity(
                                sender,
                                sms_log.sender_phone,
                                sms_log.phone_number,
                                sms_log.message,
                                sms_log.status,
                                count_sms(sms_log.message),
                                sender.promotion_internal_sms,
                                sender.promotion_external_sms
                            )
                            failed_count += 1
                        continue

                    name = contact.name if contact else "Quý Khách"
                    short_name = contact.short_name if contact else "Quý Khách"
                    apartment_code = contact.apartment_code if contact else ""
                    logger.debug(
                        f"Contact: {contact}, Name: {name}, Short Name: {short_name}, Apartment Code: {apartment_code}")

                    # Sử dụng format để thay thế biến trong message
                    message_text = cur_campaign.message.format(
                        fullname=name,
                        name=short_name,
                        phone=phone,
                        apartment_code=apartment_code
                    )

                    logger.debug("message_text: ", message_text)
                    logger.debug("message in send campaign:", contact.message if contact else cur_campaign.message)

                    result = sender.send_sms(to=phone, message=contact.message if contact else message_text,
                                             campagin=cur_campaign)

                    cur_campaign = Campaign.objects.filter(id=campaign_id).first()

                    if result['status'] == "precondition_failed":
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='precondition_failed',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        consecutive_timeout = False
                    elif result['status'] == "failed":
                        logger.debug("campaign của số bị failed: ", campaign)
                        logger.debug("sđt bị fail:", phone)
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='failed',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        consecutive_timeout = False
                        if cur_campaign.stop_when_failed == True:
                            logger.debug("dừng luôn khi có 1 sms thất bại...")
                            cur_campaign.status = 'failed'
                            cur_campaign.cancelled = True
                            cur_campaign.save(update_fields=['status', 'cancelled'])

                    elif result['status'] == "timeout":
                        logger.debug("campaign của số bị timeout: ", campaign)
                        logger.debug("sđt bị timeout:", phone)
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='timeout',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        if consecutive_timeout:
                            logger.error(f"Consecutive timeouts detected. Stopping campaign {campaign_id}.")
                            cur_campaign.status = 'failed'
                            cur_campaign.cancelled = True
                            cur_campaign.save(update_fields=['status', 'cancelled'])

                        consecutive_timeout = True
                    elif result['status'] == "sent":
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='sent',
                            sent_at=timezone.now()
                        )
                        consecutive_timeout = False

                    # Delay giữa các tin nhắn
                    time.sleep(cur_campaign.delay_ms / 1000.0)

                except Exception as e:
                    logger.error(f"Error sending SMS to {phone}: {str(e)}")
                    Sms.objects.filter(
                        campaign=cur_campaign,
                        phone_number=phone
                    ).update(
                        status='failed',
                        sent_at=timezone.now()
                    )
                    failed_count += 1
                    consecutive_timeout = False

            # Update campaign status
            cur_campaign = Campaign.objects.filter(id=campaign_id).first()
            if failed_count == len(cur_campaign.phone_numbers):
                cur_campaign.status = 'failed'
            # else:

            #     campaign.status = 'done'
            cur_campaign.save()

        except Exception as e:
            logger.error(f"Campaign {campaign_id} failed: {str(e)}")
            Campaign.objects.filter(id=campaign_id).update(status='failed')

    @staticmethod
    def send_single_sms(phone, message, sender_phone):
        """Send single SMS"""
        # logger.debug('phone:',phone)
        # logger.debug('message:',message)
        # logger.debug('sender_phone:',sender_phone)
        normalized_phone = CampaignService.normalize_phone(phone)
        # logger.debug('sender_phone:',sender_phone)
        sender = Sender.objects.filter(phone_number=sender_phone).first()
        # logger.debug('sender:',sender)
        if not sender:
            raise ValidationError('Không tìm thấy thông tin người gửi')

        return sender.send_sms(to=normalized_phone, message=message)

    @staticmethod
    def check_balance(sender_phone):
        """Check SMS balance"""
        sender = Sender.objects.filter(phone_number=sender_phone).first()
        if not sender:
            raise ValidationError('Không tìm thấy thông tin người gửi')

        try:
            sms_api_url = sender.SMS_API_URL
            if "0.0.0.0" in sms_api_url:
                sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
            logger.debug("check balance service phone:", sender_phone)
            logger.debug("sms_api_url:", sms_api_url)
            logger.debug("ip_address", sender.ip_address)

            response = requests.post(
                f"{sms_api_url}/check-balance/",
                data={
                    'ip_address': sender.ip_address,
                    'password': sender.password,
                }
            )
            resp_json = response.json()
            logger.debug("Response:", resp_json)

            # Lấy tin nhắn (nếu API trả trực tiếp message thì fallback)
            message_text = None
            if "data" in resp_json and "balance" in resp_json["data"]:
                message_text = resp_json["data"]["balance"]["message"]
            else:
                message_text = resp_json.get("message", "")

            # Regex tìm TKC, TK no, HSD
            import re
            tkc_match = re.search(r"TKC\s+(\d+)", message_text)
            tk_no_match = re.search(r"TK\s*no\s+(\d+)", message_text, flags=re.IGNORECASE)
            hsd_match = re.search(r"HSD:\s*([0-9: ]+-[0-9-]+)", message_text)

            tkc_balance = int(tkc_match.group(1)) if tkc_match else None
            tk_no_balance = int(tk_no_match.group(1)) if tk_no_match else None
            hsd = hsd_match.group(1).strip() if hsd_match else None

            # Trả cả raw response + số TKC + TK no + HSD
            return {
                "raw": resp_json,
                "tkc_balance": tkc_balance,
                "tk_no_balance": tk_no_balance,
                "hsd": hsd
            }

        except requests.RequestException as e:
            logger.debug("Lỗi:", e)
            raise ValidationError('Không thể kiểm tra số dư')

    @staticmethod
    def retry_campaign(campaign_id):
        """Retry sending only failed SMS in a campaign"""
        try:
            campaign = Campaign.objects.get(id=campaign_id)
            logger.debug("campaign in retry:", campaign)

            campaign.status = 'running'
            campaign.save(update_fields=['status'])
            campaign.refresh_from_db()

            sender = Sender.objects.filter(phone_number=campaign.sender_phone).first()
            if not sender:
                raise Exception("Không tìm thấy sender phù hợp")

            failed_sms_list = Sms.objects.filter(campaign=campaign, status__in=["failed", "precondition_failed"])
            logger.debug("failed_sms_list:", failed_sms_list)
            if not failed_sms_list.exists():
                logger.info(f"Campaign {campaign_id} không có SMS nào failed để retry.")
                return {"message": "Không có SMS nào cần retry"}

            failed_count = 0
            success_count = 0

            total_internal_sms = 0
            total_external_sms = 0

            campaign.cancelled = False
            campaign.save(update_fields=["cancelled"])
            campaign.refresh_from_db()

            consecutive_timeout = False
            # for sms in failed_sms_list:
            #     if detect_carrier(sms.sender_phone) == detect_carrier(sms.phone_number):
            #         total_internal_sms += count_sms(sms.message)
            #     else: total_external_sms += count_sms(sms.message)

            for sms in failed_sms_list:
                phone = sms.phone_number
                if not CampaignService.is_valid_phone(phone):
                    sms.status = "precondition_failed"
                    sms.sent_at = timezone.now()
                    sms.save(update_fields=["status", "sent_at"])
                    sms.refresh_from_db()
                    log = logactivity(
                        sender,
                        sms.sender_phone,
                        sms.phone_number,
                        sms.message,
                        sms.status,
                        count_sms(sms.message),
                        sender.promotion_internal_sms,
                        sender.promotion_external_sms
                    )
                    failed_count += 1
                    continue

                cur_campaign = Campaign.objects.get(id=campaign_id)
                if cur_campaign.cancelled == True:
                    logger.debug("Campaign đã bị hủy, dừng gửi SMS.")
                    cur_campaign.status = 'failed'
                    cur_campaign.save(update_fields=['status'])
                    Sms.objects.filter(
                        campaign=cur_campaign,
                        phone_number=phone
                    ).update(
                        status='failed',
                        sent_at=timezone.now()
                    )
                    sms.refresh_from_db()
                    log = logactivity(
                        sender,
                        sms.sender_phone,
                        sms.phone_number,
                        sms.message,
                        sms.status,
                        count_sms(sms.message),
                        sender.promotion_internal_sms,
                        sender.promotion_external_sms
                    )
                    failed_count += 1
                    continue
                try:

                    message_text = sms.message if sms.message else campaign.message
                    logger.debug("message_text:", message_text)
                    sms.status = "pending"
                    sms.created_at = timezone.now()  # update lại thời gian gửi
                    sms.save(update_fields=["status", "created_at"])
                    result = sender.send_sms(to=phone, message=message_text, campagin=cur_campaign)

                    cur_campaign = Campaign.objects.filter(id=campaign_id).first()
                    cur_sms = Sms.objects.filter(id=sms.id).first()

                    logger.debug("result:", result)

                    if result['status'] == "precondition_failed":
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='precondition_failed',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        consecutive_timeout = False
                    elif result['status'] == "failed":
                        logger.debug("campaign của số bị failed: ", campaign)
                        logger.debug("sđt bị fail:", phone)
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='failed',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        consecutive_timeout = False
                        if cur_campaign.stop_when_failed == True:
                            logger.debug("dừng luôn khi có 1 sms thất bại...")
                            cur_campaign.status = 'failed'
                            cur_campaign.cancelled = True
                            cur_campaign.save(update_fields=['status', 'cancelled'])

                    elif result['status'] == "timeout":
                        logger.debug("campaign của số bị timeout: ", campaign)
                        logger.debug("sđt bị timeout:", phone)
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='timeout',
                            sent_at=timezone.now()
                        )
                        failed_count += 1
                        if consecutive_timeout:
                            logger.error(f"Consecutive timeouts detected. Stopping campaign {campaign_id}.")
                            cur_campaign.status = 'failed'
                            cur_campaign.cancelled = True
                            cur_campaign.save(update_fields=['status', 'cancelled'])

                        consecutive_timeout = True
                    elif result['status'] == "sent":
                        Sms.objects.filter(
                            campaign=cur_campaign,
                            phone_number=phone
                        ).update(
                            status='sent',
                            sent_at=timezone.now()
                        )
                        consecutive_timeout = False

                    # success_count += 1
                    # sms.sent_at = timezone.now()
                    # sms.save(update_fields=["status", "sent_at"])

                    # Delay giữa các tin nhắn
                    time.sleep(campaign.delay_ms / 1000.0)

                except Exception as e:
                    logger.error(f"Error retrying SMS to {phone}: {str(e)}")
                    sms.refresh_from_db()
                    sms.status = "failed"
                    sms.sent_at = timezone.now()
                    sms.save(update_fields=["status", "sent_at"])
                    failed_count += 1
                    log = logactivity(
                        sender,
                        sms.sender_phone,
                        sms.phone_number,
                        sms.message,
                        sms.status,
                        count_sms(sms.message),
                        sender.promotion_internal_sms,
                        sender.promotion_external_sms
                    )

            # Update campaign status sau khi retry
            total_pending = failed_sms_list.count()
            # if success_count > 0:
            #     campaign.status = "done"
            if failed_count == total_pending:
                campaign.refresh_from_db()
                campaign.status = "failed"
                campaign.save(update_fields=["status"])

            return {
                "message": "Retry completed",
                "success_count": success_count,
                "failed_count": failed_count
            }

        except Campaign.DoesNotExist:
            raise ValidationError(f"Campaign {campaign_id} không tồn tại")
