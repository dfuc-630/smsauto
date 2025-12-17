import requests
from django.core.cache import cache
from django.conf import settings
import os
import logging
from .models_enum import MessageStatus

logger = logging.getLogger(__name__)

# AVT_MAIL_URL = getattr(settings, 'AVT_EMAIL_HOST', 'https://mail.live.avtvn.com')
AVT_MAIL_URL = getattr(settings, 'AVT_EMAIL_HOST', 'http://localhost:8001')
AVT_USERNAME = getattr(settings, 'AVT_EMAIL_USER', 'test_user:***').split(':')[0]
AVT_PASSWORD = getattr(settings, 'AVT_EMAIL_USER', 'xxxx:Test@123').split(':')[-1]
AVT_TOKEN_KEY = f'ad48c6005589e1677098b734d47e6df86c03f1f4-{AVT_MAIL_URL}'

login_api = f'{AVT_MAIL_URL}/api/v1/auth/login'
mail_create_api = f'{AVT_MAIL_URL}/api/v1/email/create'


def get_avt_log_token():
    res = requests.post(login_api, json=dict(username=AVT_USERNAME, password=AVT_PASSWORD))
    return res.json().get('token')


def get_avt_log_headers(renew=False):
    if not renew and cache.get(AVT_TOKEN_KEY):
        headers = cache.get(AVT_TOKEN_KEY)
    else:
        headers = {'Authorization': f'Bearer {get_avt_log_token()}'}
        cache.set(AVT_TOKEN_KEY, headers, 24 * 60 * 60)
    return headers


def send_email_resp(sender='', recipient_list=None, subject=None, email_body=None, email_body_html=None,
                    callback_url=None, password=None, attachments=None, recipient=None, content=None, vendor='google',
                    sender_name='', bcc=None, cc=None):
    # def send_email(subject, body, sender, recipients, password, attachments=None):
    headers = get_avt_log_headers()
    if not sender:
        # sender = getattr(settings, 'DEFAULT_EMAIL_TO_SEND', 'contact@avtvn.com').split(':')[0]
        sender = os.getenv('DEFAULT_EMAIL_TO_SEND', 'avttest0001@gmail.com')
        password = os.getenv('DEFAULT_EMAIL_PASSWORD', 'buzy jbud futm eiwi')
    # if not sender_name:
    #     sender_name = os.getenv('SENDER_NAME')
    attachments = attachments or {}
    files = {_: open(attachments[_], 'rb') for _ in attachments if os.path.isfile(attachments[_])}
    post_data = {
        'vendor': vendor,
        'sender': sender,
        'sender_name': sender_name,
        'subject': subject or "[AVT] User Information",
        'content': email_body_html or content or email_body or "Hi, \nNice to meet you",
        'recipients': recipient_list or recipient or ['contact@avtvn.com'],
        'cc': cc or cc or '',
        'bcc': bcc or bcc or '',
        'callback_url': f'{callback_url}'
    }
    if password:
        post_data['sender_password'] = password

    try:
        resp = requests.post(mail_create_api, data=post_data, headers=headers, files=files)
        if resp.status_code == 401:  # Kiểm tra nếu mã trạng thái là 401
            logger.info('Headers expired, renewing...')
            headers = get_avt_log_headers(renew=True)
            resp = requests.post(mail_create_api, data=post_data, headers=headers, files=files)
        if not resp.ok:
            logger.info(f'ERROR - SendingEmail: {resp.text}')
        return resp.ok, resp.text
    except Exception as ex:
        logger.exception(ex)
        return False, str(ex)


def send_email(*args, **kwargs):
    res, error = send_email_resp(*args, **kwargs)
    return res


send_mail = send_email
