import json
import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
from avtutils.models import Template, PiplineConfiguration
import logging
import csv, io, os
from pathlib import Path
from django.core.management import call_command
from avtutils.task import start_worker, start_repeat_worker, get_all_task_progress

from . import Job

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent


class Command(BaseCommand):
    # def add_arguments(self, parser):
    #     # parser.add_argument('--csv-perms', nargs='+', type=str)
    #     parser.add_argument('--csv-perm', type=str)
    #     parser.add_argument('--csv-template', type=str)

    def handle(self, *args, **options):
        # for csv_file in options.get('--csv-perms', []):
        start_worker('data_export')
        start_repeat_worker('inbox_update_worker')
        start_repeat_worker('auto_check_sender')
        start_repeat_worker('update_status_sms_worker')
        start_repeat_worker('update_status_campaign_worker')
        start_repeat_worker('process_contact_file')
        start_repeat_worker('process_transform_customer')

        # start_repeat_worker('dcom_sender_run_campaign')
        start_repeat_worker('http_sender_run_campaign')
        while True:
            tasks = get_all_task_progress()
            # logger.info(f'WORKERS: there are {len(tasks)} has been run')
            logger.warn(f'WORKERS: there are {len(tasks)} has been run {",".join([t.name for t in tasks])}')
            time.sleep(60)
