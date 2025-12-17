from django.utils import timezone
from django.db.utils import OperationalError
import logging

logger = logging.getLogger(__name__)


class Job(object):

    def __init__(self, func, seconds=3600):
        self.next_run = timezone.now()
        self.repeat_time = seconds
        self.func = func

    def ready(self):
        return timezone.now() > self.next_run

    def run(self, *args, **kwargs):
        try:
            res = self.func(*args, **kwargs)
            self.next_run = timezone.now() + timezone.timedelta(seconds=self.repeat_time)
        except OperationalError as ex:
            logger.exception(ex)
            raise ex
        except Exception as ex:
            logger.exception(ex)
            res = None
        return res

    def run_if_ready(self, *args, **kwargs):
        if self.ready():
            return self.run(*args, **kwargs)
        return None
