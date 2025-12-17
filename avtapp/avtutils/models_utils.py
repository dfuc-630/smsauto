import hashlib
from functools import partial
from django.contrib.auth.models import User, Group
import os
import fnmatch
import logging

logger = logging.getLogger(__name__)

allow_domains = [f'{_.strip()}' for _ in os.environ.get('USER_MANAGER_ALLOW_DOMAINS', 'avtvn.com').split(',')]
allow_create_user = os.environ.get('USER_MANAGER_CREATE_USER', '').strip().lower() != 'false'


def hash_file(file, block_size=65536):
    hasher = hashlib.md5()
    sha256 = hashlib.sha256()
    for buf in iter(partial(file.read, block_size), b''):
        hasher.update(buf)
        sha256.update(buf)

    return f'{hasher.hexdigest()}{sha256.hexdigest()}'


def check_valid_email(email):
    email_domain = email.split('@')[-1]
    domain_matched = any(fnmatch.filter([email_domain], _) for _ in allow_domains)
    if not domain_matched:
        logger.error(f'Email {email} => {email_domain} is not matched')
        return False
    return True


def sync_user_profile(data, valid_user_func=None):
    valid_user_func = valid_user_func or check_valid_email
    if not valid_user_func(data['email']):
        raise ValueError('Account has been deleted or duplicated')

    if User.objects.filter(email=data['email']).count() > 1:
        raise ValueError('Account has been deleted or duplicated')

    exists_user = User.objects.filter(email=data['email']).first()
    if exists_user:
        if exists_user.first_name != data['first_name'] or exists_user.last_name != data['last_name']:
            exists_user.first_name = data['first_name']
            exists_user.last_name = data['last_name']
            exists_user.save()
        return exists_user

    if allow_create_user:
        auth_user, user_created = User.objects.get_or_create(
            email=data['email'],
            defaults=dict(
                username=data['username'], first_name=data['first_name'], last_name=data['last_name'], is_active=True)
        )
        return auth_user
