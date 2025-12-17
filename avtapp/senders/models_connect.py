import requests
from django.utils import timezone
from rest_framework.exceptions import ValidationError
import logging
from smsactivitylog.models import SmsActivityLog
import re
from apputils.telecom import normalize_phone, denormalize_phone, detect_carrier

logger = logging.getLogger()


class BaseSender(object):
    def __init__(self, model):
        self.model = model

    def read_sms(self, received_phone=None):
        raise ValueError("Loại Sender không hợp lệ")


class DcomSender(BaseSender):

    def read_sms(self, received_phone=None):
        return self.model._read_sms_dcom(received_phone)


class HttpSmsSender(BaseSender):
    def read_sms(self, received_phone=None):
        return self.model._read_sms_http(received_phone)


def get_sender(model):
    if model.sender_type == "dcom":
        return DcomSender(model)
    elif model.sender_type == "http":
        return HttpSmsSender(model)
    raise ValueError('sender type are not fit')


def get_threads(BASE_URL, headers, owner):
    url = f"{BASE_URL}/v1/message-threads?owner={owner}"
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    # logger.debug("Threads response:", resp.json())
    return resp.json().get("data", [])


# 2. Lấy tin nhắn theo thread/contact


def check_sms_status(sms_log, sms_api_url, to, x_api_key, timeout_seconds=180, poll_interval=2):
    """
    Kiểm tra trạng thái gửi SMS qua API, có polling cho đến khi hết timeout.
    Trả về tuple: (api_status, sent_at_val)
    """
    try:
        get_resp = requests.get(
            f"{sms_api_url}/v1/messages",
            params={
                "owner": denormalize_phone(sms_log.sender_phone),
                "contact": denormalize_phone(to),
                "limit": 5  # đổi từ 1 thành 5
            },
            headers={"X-API-Key": x_api_key},
            timeout=15
        )
        logger.debug("Status code:", get_resp.status_code)
        logger.debug("Response text:", get_resp.text)

        get_resp.raise_for_status()
        get_data = get_resp.json()
        messages = get_data.get("data", [])

        if messages:
            for msg in messages:
                if msg.get("request_id") == sms_log.request_id:
                    logger.debug('messages[i].get("request_id")', msg.get("request_id"))
                    logger.debug('sms_log.request_id', sms_log.request_id)
                    api_status = msg.get("status", "pending")
                    sent_at_val = msg.get("sent_at") or timezone.now()
                    return api_status, sent_at_val

            # Nếu không có message nào match request_id
            logger.debug(f"Không tìm thấy message phù hợp (request_id={sms_log.request_id})")
            return "pending", None
        else:
            logger.debug("Không có message nào trong response")
            return "pending", None

    except requests.RequestException as e:
        logger.debug(f"Lỗi khi gọi GET /messages: {e}")
        return "error", None


def sender_check_balance(sender_phone, sms_api_url, ip_address, password):
    """Check SMS balance"""
    # sender = Sender.objects.filter(phone_number=sender_phone).first()
    # if not sender:
    #     raise ValidationError('Không tìm thấy thông tin người gửi')

    try:
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")
        logger.debug("check balance service phone:", sender_phone)
        logger.debug("sms_api_url:", sms_api_url)
        logger.debug("ip_address", ip_address)

        response = requests.post(
            f"{sms_api_url}/check-balance/",
            data={
                'ip_address': ip_address,
                'password': password,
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


def get_messages(BASE_URL, headers, owner_number, contact_number):
    logger.debug(f"Lấy tin nhắn giữa {owner_number} và {contact_number}")
    url = f"{BASE_URL}/v1/messages?owner={owner_number}&contact={contact_number}"
    # params = {
    #     "owner": owner_number,   # số điện thoại của SIM/máy bạn
    #     "contact": contact_number # số contact trong thread
    # }
    resp = requests.get(url, headers=headers)
    resp.raise_for_status()
    # logger.debug("Messages response:", resp.json())
    return resp.json().get("data", [])


def logactivity(sender=None, sender_phone=None, receiver_phone=None, message=None, status=None, sms_count=None,
                internal_sms_left=None, external_sms_left=None, pre_balance=None, after_balance=None):
    log = SmsActivityLog.objects.create(
        sender=sender,
        sender_phone=sender_phone,
        receiver_phone=receiver_phone,
        message=message,
        status=status,
        sms_count=sms_count,
        internal_sms_left=internal_sms_left,
        external_sms_left=external_sms_left,
        pre_balance=pre_balance,
        after_balance=after_balance,
    )
    return log


