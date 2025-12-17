import logging

from apputils.telecom import detect_carrier, count_sms

# Tạo logger cho SMS
sms_logger = logging.getLogger('sms_logs')
sms_logger.setLevel(logging.INFO)

# Tạo file handler
file_handler = logging.FileHandler('sms_activity.log')
file_handler.setLevel(logging.INFO)

# Tạo formatter
formatter = logging.Formatter('%(asctime)s | %(message)s')
file_handler.setFormatter(formatter)

# Thêm handler vào logger
sms_logger.addHandler(file_handler)


def log_sms_activity(sender_phone, receiver_phone, message, status, internal_sms_left=None, external_sms_left=None,
                     pre_balance=None, after_balance=None):
    """Log SMS activity với đầy đủ thông tin"""
    is_internal = detect_carrier(sender_phone) == detect_carrier(receiver_phone)
    sms_count = count_sms(message)

    log_msg = (
        f"SENDER: {sender_phone} | "
        f"RECEIVER: {receiver_phone} | "
        f"STATUS: {status} | "
        f"SMS COUNT: {sms_count} | "
        f"TYPE: {'Internal' if is_internal else 'External'} | "
        f"REMAINING: {internal_sms_left if is_internal else external_sms_left} SMS | "
        f"PRE_BALANCE: {pre_balance} | "
        f"AFTER_BALANCE: {after_balance} | "
    )
    sms_logger.info(log_msg)


def log_sms_error(error_msg):
    sms_logger.error(error_msg)
