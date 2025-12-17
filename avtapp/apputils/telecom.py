import phonenumbers
from phonenumbers import carrier as phonenumbers_carrier
import re, random
from django.db import models
from django.utils.translation import gettext_lazy as _


class TeleCarrier(models.TextChoices):
    # [('1', 'EN'), ('2', 'VI')]
    viettel = 'viettel', _('Viettel')
    mobifone = 'mobifone', _('Mobifone')
    vinaphone = 'vinaphone', _('Vinaphone')
    vietnamobile = 'vietnamobile', _('Vietnamobile')
    ko_xd = 'Không xác định', _('Không xác định')
    other = 'other', _('Other')


def normalize_phone(phone: str) -> str:
    """Chuẩn hóa số điện thoại về dạng 0xxxxxxxxx"""
    if not phone:
        return phone
    phone = phone.strip()
    if phone.startswith('+84'):
        return '0' + phone[3:]
    elif phone.startswith('84') and len(phone) > 9:
        return '0' + phone[2:]
    return phone


def denormalize_phone(phone: str) -> str:
    """
    Chuyển số điện thoại từ dạng 0xxxxxxxxx về dạng +84xxxxxxxx
    """
    if not phone:
        return phone
    phone = phone.strip()
    if phone.startswith('0') and len(phone) > 9:
        # 0919168622 -> +84919168622
        return '+84' + phone[1:]
    return phone


unknown_carrier = "Không xác định"


def detect_carrier(phone_number: str) -> str:
    """Xác định nhà mạng từ số điện thoại"""
    if not phone_number:
        return unknown_carrier

    normalized = phone_number.strip().replace(" ", "")
    if normalized.startswith("0"):
        normalized = "+84" + normalized[1:]
    elif not normalized.startswith("+"):
        normalized = "+84" + normalized

    try:
        parsed_number = phonenumbers.parse(normalized, None)
        name = phonenumbers_carrier.name_for_number(parsed_number, "en")
        return name.replace(" Mobile", "").strip() if name else unknown_carrier
    except Exception:
        return unknown_carrier


def is_personal_phone(phone: str) -> bool:
    if len(phone) < 5:
        return True
    """Validate phone number"""
    return bool(re.match(r'^(0?\d{9})$', phone))


def count_sms(noi_dung: str):
    """
    Tính xem nội dung cần gửi sẽ bị chia thành bao nhiêu SMS
    theo quy định của MobiFone:
    - Nếu có dấu (Unicode):
        * <= 70 ký tự: 70 ký tự/SMS
        * > 70 ký tự: 67 ký tự/SMS
    - Nếu không dấu (GSM 7-bit):
        * <= 160 ký tự: 160 ký tự/SMS
        * > 160 ký tự: 153 ký tự/SMS
    """

    def co_dau(s: str):
        for c in s:
            if ord(c) > 127:
                return True
        return False

    length = len(noi_dung)
    if length == 0:
        return 0

    if co_dau(noi_dung):  # có dấu
        if length <= 70:
            max_ky_tu = 70
        else:
            max_ky_tu = 67
    else:  # không dấu
        if length <= 160:
            max_ky_tu = 160
        else:
            max_ky_tu = 153

    so_sms = (length + max_ky_tu - 1) // max_ky_tu
    return so_sms


def add_random_space(message):
    idx = random.randrange(len(message) + 1)  # +1 allows inserting at the very end
    result = message[:idx] + " " + message[idx:]
    return result
