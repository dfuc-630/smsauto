import hashlib
import random

from apputils.telecom import add_random_space


def get_hash(full_txt):
    return hashlib.sha256(full_txt.encode()).hexdigest()


def generate_message_for_contact(message, phone, contact):
    # if not contact:
    #     return message

    name = contact.name if contact else "Quý Khách"
    short_name = contact.short_name if contact else "Quý Khách"
    apartment_code = contact.apartment_code if contact else ""
    # logger.debug(f"Contact: {contact}, Name: {name}, Short Name: {short_name}, Apartment Code: {apartment_code}")

    # Sử dụng format để thay thế biến trong message
    message_text = message.format(fullname=name, name=short_name, phone=phone, apartment_code=apartment_code)

    sms_message = random.choice(message_text.split('|'))

    return add_random_space(sms_message)
