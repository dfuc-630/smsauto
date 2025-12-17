import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
import logging
import csv, io, os

from . import Job
from avtutils.audit import *
from avtutils.models import *

logger = logging.getLogger(__name__)


def run_test_audit():
    e = Template.objects.filter().first()
    action = 'change'
    comment = 'let go'
    app_domain = '127.0.0.1'
    u = User.objects.filter().last()
    log_action(e, e, action, comment, app_domain, u, '')

    print(get_actions(e, e, app_domain=app_domain, actor=u))


class Command(BaseCommand):
    # def add_arguments(self, parser):
    #     parser.add_argument('csv', nargs='+', type=str)

    def handle(self, *args, **options):
        run_test_audit()
