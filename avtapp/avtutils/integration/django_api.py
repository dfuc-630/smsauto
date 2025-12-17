import requests
from django.core.cache import cache
from django.conf import settings
import os
import logging

logger = logging.getLogger(__name__)


class AvtApi(object):

    def __init__(self, url, username, password):
        self.main_url = f'{url}'.strip('/')
        self.main_url = self.main_url if self.main_url.startswith('http') else f'https://{self.main_url}'

        self.api_login = f'{self.main_url}/api/v1/auth/login'
        self.token_key = f'token-{hash(self.main_url)}-{hash(username)}-{hash(password)}'
        self.username = username
        self.password = password

    def get_auth_token(self):
        try:
            res = requests.post(self.api_login, json=dict(username=self.username, password=self.password))
            if res.ok:
                return res.json().get('token')
            logger.info(f'get_auth_token-{self.main_url}: {res.text}')
        except Exception as ex:
            logger.exception(ex)
        return None

    def get_auth_headers(self, renew=False):
        token = cache.get(self.token_key)
        if not renew and token:
            headers = token
        else:
            new_token = self.get_auth_token()
            if not new_token:
                return None
            headers = {'Authorization': f'Bearer {new_token}'}
            cache.set(self.token_key, headers, 24 * 60 * 60)
        return headers

    def update_headers(self, **kwargs):
        headers = kwargs.get('headers') or {}
        post_headers = self.get_auth_headers()
        try:
            if post_headers:
                post_headers.update(headers)
        except Exception as ex:
            logger.exception(ex)
        post_headers = post_headers if post_headers else headers
        kwargs['headers'] = post_headers
        return kwargs

    def get(self, url, *args, **kwargs):
        kwargs = self.update_headers(**kwargs)
        url = f'{self.main_url}/{url.strip("/")}'
        return requests.get(url, *args, **kwargs)

    def post(self, url, *args, **kwargs):
        kwargs = self.update_headers(**kwargs)
        url = f'{self.main_url}/{url.strip("/")}'
        return requests.post(url, *args, **kwargs)
