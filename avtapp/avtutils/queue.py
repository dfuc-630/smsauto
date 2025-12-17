import redis
from redis.retry import Retry
from redis.exceptions import (TimeoutError, ConnectionError)
from redis.backoff import ExponentialBackoff

REDIS_SERVER_CONF = {
    'servers': {
        'main': {
            'HOST': 'X.X.X.X',
            'PORT': 6379,
            'DATABASE': 0,
            'LOCATION': ''
        }
    }
}

try:
    # override setting in case using django
    from django.conf import settings

    REDIS_SERVER_CONF = settings.REDIS_SERVER_CONF
except Exception as ex:
    print(ex)

redis_pool = None


def get_redis_pool(server_key='main'):
    global redis_pool
    if redis_pool:
        return redis_pool
    redis_server_conf = REDIS_SERVER_CONF['servers'].get(server_key, 'main')
    if redis_server_conf.get('LOCATION'):
        redis_pool = redis.ConnectionPool.from_url(redis_server_conf.get('LOCATION'))
    else:
        redis_pool = redis.ConnectionPool(host=redis_server_conf['HOST'], port=redis_server_conf['PORT'],
                                          db=redis_server_conf['DATABASE'])
    return redis_pool


class AVTRedis(object):
    def __init__(self, server_key='main'):
        # connect client with exponential backoff retry
        self.r = redis.StrictRedis(connection_pool=get_redis_pool(),
                                   retry=Retry(ExponentialBackoff(cap=10, base=1), 25),
                                   retry_on_error=[ConnectionError, TimeoutError, ConnectionResetError],
                                   health_check_interval=1)

    def __getattr__(self, item, *args, **kwargs):
        return getattr(self.r, item, *args, **kwargs)

    def get(self, key, *args, **kwargs):
        return self.r.get(key)

    def set(self, key, value):
        return self.r.set(key, value)

    def lpush(self, name, values):
        return self.r.lpush(name, values)

    def rpop(self, name, count=1):
        return self.r.rpop(name, count=count)

    def llen(self, name):
        return self.r.llen(name)

    def setex(self, name, time, value):
        return self.r.setex(name, time, value)


queue_redis = AVTRedis()