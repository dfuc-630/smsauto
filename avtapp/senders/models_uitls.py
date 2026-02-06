import time, random
from datetime import datetime, timedelta, date
import requests
import uuid
from django.utils import timezone
from django.db.models import F
import logging
import re
from contact.models import Contact
from sms.models import Sms, SmsStatus

from campaign.models import Campaign, CampaignStatus
from apputils.telecom import normalize_phone, detect_carrier, is_personal_phone, add_random_space
from realestate.utils import generate_message_for_contact
from apputils.telecom import count_sms, denormalize_phone
from .models import Sender, SenderStatus, SenderReport

logger = logging.getLogger(__name__)


def sender_send_message_pre_check(sender, to, message, request_id=None):
    precondition_failed = False
    sms_pages = count_sms(message)
    if len(to) < 5:  # check send to carrier number
        pass
    elif detect_carrier(sender.phone_number) == detect_carrier(to):
        if sender.promotion_internal_sms < sms_pages or not sender.allow_internal:
            precondition_failed = True
        else:
            # sender.promotion_internal_sms -= sms_pages
            Sender.objects.filter(id=sender.id).update(promotion_internal_sms=F('promotion_internal_sms') - sms_pages)
    elif detect_carrier(sender.phone_number) != detect_carrier(to):
        if sender.promotion_external_sms < sms_pages or not sender.allow_external:
            precondition_failed = True
        else:
            # sender.promotion_external_sms -= sms_pages
            Sender.objects.filter(id=sender.id).update(promotion_external_sms=F('promotion_external_sms') - sms_pages)
    elif sender.promotion_date < timezone.now():
        precondition_failed = True
    return precondition_failed


def http_sender_send_message(sender, to, message, request_id=None):
    if sender_send_message_pre_check(sender, to, message, request_id):
        return dict(status=SmsStatus.precondition_failed)

    sms_api_url = sender.SMS_API_URL
    if "0.0.0.0" in sms_api_url:
        sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")

    response = requests.post(
        f"{sms_api_url}/v1/messages/send/",
        json={"content": message,
              "encrypted": False,
              'request_id': str(request_id),
              "from": denormalize_phone(sender.phone_number),
              "to": denormalize_phone(to), },
        headers={"X-API-Key": sender.x_api_key, "Content-Type": "application/json"},
        timeout=15
    )
    if response.text:
        result = response.json()
    else:
        result = None
    if response.status_code != 200 or result.get("status") != "success":
        print("HTTP SEND SMS FAILED:", response.status_code, result)
        return dict(status=SmsStatus.failed)
    else:
        print("HTTP SEND SMS SUCCESS:", result)
        return dict(status=SmsStatus.sending)


def dcom_sender_send_message(sender, to, message, request_id=None):
    if sender_send_message_pre_check(sender, to, message, request_id):
        return dict(status=SmsStatus.precondition_failed)

    sms_api_url = sender.SMS_API_URL
    if "0.0.0.0" in sms_api_url:
        sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
    response = requests.post(
        f"{sms_api_url}/send-sms/",
        data={'phone_number': to, 'message': message, 'ip_address': sender.ip_address, 'password': sender.password, })
    if response.text:
        result = response.json()
    else:
        result = None
    status_data = result.get("message", {})  # message chứa object kết quả

    if response.status_code != 200 or not status_data.get("success", False):
        return dict(status=SmsStatus.failed)
    else:
        return dict(status=SmsStatus.sending)


def sender_do_send_message(sender, to, message, request_id=None):
    # semd sms
    if sender.sender_type == "dcom":
        result = dcom_sender_send_message(sender, to, message, request_id)
    elif sender.sender_type == "http":
        print("sending http sms")
        result = http_sender_send_message(sender, to, message, request_id)
    return result


def sender_send_message(sender, next_sms):
    next_sms.request_id = uuid.uuid4().hex
    Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.sending, request_id=next_sms.request_id,
                                              sent_at=timezone.now(), updated_at=timezone.now())
    try:
        SenderReport.objects.filter(sender=sender, date=date.today()).update(count_total=F('count_total') + 1)
        message_text = add_random_space(next_sms.message) if len(next_sms.message) > 60 else next_sms.message
        result = sender_do_send_message(sender, next_sms.phone_number, message_text, next_sms.request_id)
    except Exception as ex:
        logger.exception(ex)
        raise ex

    if result['status'] == SmsStatus.sending:  # wait and check value for 60 second
        wait_until = timezone.now() + timedelta(seconds=60)
        while timezone.now() < wait_until and Sms.objects.filter(id=next_sms.id, status=SmsStatus.sending).exists():
            time.sleep(1)
        result['status'] = Sms.objects.filter(id=next_sms.id).values('status').first()

    # update sms after send
    if result['status'] == SmsStatus.precondition_failed:
        Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.precondition_failed, updated_at=timezone.now())
        # SenderReport.objects.filter(sender=sender, date=date.today()).update(count_fail=F('count_fail') - 1)
        return False  # sender do not set sms
    elif result['status'] == SmsStatus.failed:
        Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.failed, updated_at=timezone.now())
        SenderReport.objects.filter(sender=sender, date=date.today()).update(count_fail=F('count_fail') + 1)
    elif result['status'] == SmsStatus.timeout:
        pass
        # Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.timeout, updated_at=timezone.now())
        # stop_campaign_when_failed(campaign, f'SMS {next_sms} is timeout')
    elif result['status'] == SmsStatus.sent:
        Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.sent, sent_at=timezone.now())
        sender.sender_worker.status = SenderStatus.after_sent
        SenderReport.objects.filter(sender=sender, date=date.today()).update(count_sent=F('count_sent') + 1)
    else:
        result['status'] = SmsStatus.sending
    return result['status']


def stop_campaign_when_failed(campaign, stop_message='stop campaign'):
    if not campaign.stop_when_failed:
        return
    campaign.status = CampaignStatus.failed
    campaign.cancelled = True
    campaign.save(update_fields=['status', 'cancelled'])
    campaign_worker = campaign.campaign_worker
    campaign_worker.last_error = stop_message
    campaign_worker.save(update_fields=['last_error'])


def get_lock_time(delay):
    return delay / 3 + random.randint(0, 3 * delay) / 2


def create_sender_report(sender):
    exists = SenderReport.objects.filter(sender=sender, date=date.today()).exists()
    if exists:
        return exists
    report, _ = SenderReport.objects.get_or_create(sender=sender, date=date.today())
    return report


def sender_run_sms(sender, next_sms, allow_carriers=None, campaign=None):
    phone = next_sms.phone_number

    # precondition_failed = False
    phone_carrier = detect_carrier(phone).strip().lower()
    precondition_fail = ((not is_personal_phone(phone))
                         or (allow_carriers and phone_carrier not in allow_carriers)
                         or (not sender.allow_internal and phone_carrier == sender.carrier)
                         or (not sender.allow_external and phone_carrier != sender.carrier))
    skip_pre_check = next_sms.pic  # skip pre check if it is message send by human
    if precondition_fail and not skip_pre_check:
        Sms.objects.filter(id=next_sms.id).update(status=SmsStatus.precondition_failed, updated_at=timezone.now())
        print(f"WORKER-sender_run_campaign: SMS {next_sms} precondition failed")
        return False

    result = sender_send_message(sender, next_sms)
    if result in [SmsStatus.failed, SmsStatus.timeout] and campaign:
        stop_campaign_when_failed(campaign, f'SMS {next_sms} is {result}')

    # sender.send_sms(to=phone, message=message_text, campagin=campaign)
    # wait tối thiu 1 phut
    # delay = max(campaign.delay_ms, 180000) / 1000 if campaign else 60
    delay = 2
    lock_time = get_lock_time(delay) if result else 0
    if lock_time > 0:
        sender.sender_worker.sms_until_spam -= 1
        if sender.sender_worker.sms_until_spam <= 0:
            lock_time = get_lock_time(sender.sender_worker.sms_avoid_spam_wait)
            sender.sender_worker.sms_until_spam = sender.sender_worker.daily_sms_to_spam
        sender.sender_worker.locked_util = timezone.now() + timedelta(seconds=lock_time)
        sender.sender_worker.save(update_fields=['sms_until_spam', 'status', 'locked_util'])

    logger.info(f'WORKER-sender_run_campaign: SMS {next_sms} : {result}')
    return result


def sender_run_campaign(sender):
    if sender.sender_worker.is_looked():
        return True

    campaign = Campaign.objects.filter(status=CampaignStatus.running, sender_phone=sender.phone_number).first()
    if not campaign:
        # if sender.sender_worker.status != SenderStatus.after_sent:
        #     sender.sender_worker.locked_util = timezone.now()
        #     sender.sender_worker.save()
        return None

    campaign_allowed_carriers = campaign.allowed_carrier.lower()  # convert từ string

    while not sender.sender_worker.is_looked():
        next_sms = Sms.objects.filter(campaign=campaign, campaign__status=CampaignStatus.running,
                                      sender_phone=sender.phone_number, status=SmsStatus.pending).first()
        if not next_sms:
            break

        phone = next_sms.phone_number
        message_text = next_sms.message
        if not message_text and all(_ in campaign.message for _ in ['{', '}']):
            contact = Contact.objects.filter(phone=phone).first()
            if contact:
                message_text = generate_message_for_contact(campaign.message, phone, contact)
        if message_text and not next_sms.message:
            next_sms.message = message_text
            next_sms.save(update_fields=['message'])

        sender_run_sms(sender, next_sms, allow_carriers=campaign_allowed_carriers)


def sender_check_balance(sender):
    """Check SMS balance"""
    # sender = Sender.objects.filter(phone_number=sender_phone).first()
    # if not sender:
    #     raise ValidationError('Không tìm thấy thông tin người gửi')

    try:
        sms_api_url = sender.SMS_API_URL
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")

        response = requests.post(f"{sms_api_url}/check-balance/",
                                 data={'ip_address': sender.ip_address, 'password': sender.password, })
        resp_json = response.json()
        if "data" in resp_json and "balance" in resp_json["data"]:
            message_text = resp_json["data"]["balance"]["message"]
        else:
            message_text = resp_json.get("message", "")

        # Regex tìm TKC, TK no, HSD
        tkc_match = re.search(r"TKC\s+(\d+)", message_text)
        tk_no_match = re.search(r"TK\s*no\s+(\d+)", message_text, flags=re.IGNORECASE)
        hsd_match = re.search(r"HSD:\s*([0-9: ]+-[0-9-]+)", message_text)

        tkc_balance = int(tkc_match.group(1)) if tkc_match else None
        tk_no_balance = int(tk_no_match.group(1)) if tk_no_match else None
        hsd = hsd_match.group(1).strip() if hsd_match else None

        # Trả cả raw response + số TKC + TK no + HSD
        return {"raw": resp_json, "tkc_balance": tkc_balance, "tk_no_balance": tk_no_balance, "hsd": hsd}

    except Exception as e:
        logger.exception(e)
