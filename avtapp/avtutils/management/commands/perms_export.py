import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
import logging
import csv, io, os

from . import Job

logger = logging.getLogger(__name__)


def perm_name(obj):
    ct = obj.content_type.app_label
    name = obj.codename
    return "%s.%s" % (ct, name)


def run_export_perms(csv_file):
    roles = Group.objects.filter(name__startswith='role')
    perms = {}
    for role in roles:
        for p in role.permissions.all():
            perm_key = perm_name(p)
            if not perms.get(perm_key):
                perms[perm_key] = []
            perms[perm_key].append(role.name)
    perm_keys = sorted(perms.keys())
    num_role = max(len(_) for _ in perms.values())
    headers = ['perms'] + ['roles'] * (num_role + 1)
    with open(csv_file, 'w', newline='') as f:
        # create the csv writer
        writer = csv.writer(f, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
        # write a row to the csv file
        writer.writerow(headers)
        for key in perm_keys:
            d = [key] + sorted(perms[key])
            if not d:
                continue
            writer.writerow(d)


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('csv', nargs='+', type=str)

    def handle(self, *args, **options):
        for csv_file in options['csv']:
            run_export_perms(csv_file)
