import requests
from django.core.cache import cache
import os
import logging

logger = logging.getLogger(__name__)

AVT_LOG_URL = os.getenv('AVT_LOG_URL', 'https://audit.live.avtvn.com')
AVT_LOG_USERNAME = os.getenv('AVT_LOG_USERNAME', 'test_user')
AVT_LOG_PASSWORD = os.getenv('AVT_LOG_PASSWORD', 'Test@123')
AVT_LOG_TOKEN_KEY = 'cYZDPv5xZGN7-FjFBAjqjJRme-YWbJR4sEYgGa'

login_api = f'{AVT_LOG_URL}/api/v1/auth/login'
log_add_api = f'{AVT_LOG_URL}/api/v1/log/add'
log_get_api = f'{AVT_LOG_URL}/api/v1/log/get'


def get_avt_log_token():
    res = requests.post(login_api, json=dict(username=AVT_LOG_USERNAME, password=AVT_LOG_PASSWORD))
    return res.json().get('token')


def get_avt_log_headers(renew=False):
    if not renew and cache.get(AVT_LOG_TOKEN_KEY):
        headers = cache.get(AVT_LOG_TOKEN_KEY)
    else:
        headers = {'Authorization': f'Bearer {get_avt_log_token()}'}
        cache.set(AVT_LOG_TOKEN_KEY, headers, 24 * 60 * 60)
    return headers


def get_app_label(obj):
    try:
        settings_app = os.environ.setdefault('DJANGO_SETTINGS_MODULE', '').split('.')[0]
        app_label = f'{settings_app}.{obj._meta.app_label}'
        return app_label
    except:
        return 'n/a'


def get_model_name(obj):
    try:
        model = f'{obj._meta.model_name}'
        # {obj.__class__.__name__}
        return model
    except:
        return 'n/a'


def log_action(request, obj, action, comment, app_domain=None, actor=None, change=None):
    app_domain = app_domain or request.get_host()
    app_label = get_app_label(obj)
    model = get_model_name(obj)
    actor = actor or request.user
    app_actor_id = actor.id
    full_name = f'{actor.first_name} {actor.last_name}'
    # app_actor_username = actor.username
    app_actor_username = full_name
    app_actor_email = actor.email
    object_id = obj.id
    object_repr = f'{obj}'
    action = action
    change = change
    comment = comment

    data = dict(app_domain=app_domain, app_label=app_label, model=model, app_actor_id=app_actor_id,
                app_actor_username=app_actor_username, app_actor_email=app_actor_email, object_id=object_id,
                object_repr=object_repr, action=action, change=change, comment=comment)

    headers = get_avt_log_headers()
    resp = requests.post(log_add_api, headers=headers, json=data)
    if not resp.ok:
        resp = requests.post(log_add_api, headers=get_avt_log_headers(renew=True), json=data)
    if not resp.ok:
        logger.error(f'ERROR: {resp} - {resp.text}')
        return False
    return True


def get_actions(request, obj, action=None, app_domain=None, actor=None, sort='', per_page=10, page=1, ):
    app_domain = app_domain or request.get_host()
    app_label = get_app_label(obj)
    model = get_model_name(obj)
    actor = actor or request.user
    app_actor_id = actor.id
    # app_actor_username = actor.username
    # app_actor_email = actor.email
    object_id = obj.id
    # object_repr = f'{obj}'
    params = dict(app_domain=app_domain, app_label=app_label, model=model, app_actor_id=app_actor_id,
                  object_id=object_id,
                  fields=['object_id', 'app_actor_username', 'action', 'change', 'comment', 'action_time'],
                  sort=sort, per_page=per_page, page=page)
    if action:
        params['action'] = action
    headers = get_avt_log_headers()
    resp = requests.get(log_get_api, headers=headers, params=params)
    if not resp.ok:
        logger.error(f'ERROR: {resp} - {resp.text}')
        return []
    # logger.info(resp.json())
    return resp.json()
