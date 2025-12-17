import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
import logging
import csv, io, os

from . import Job

logger = logging.getLogger(__name__)


def delete_wrong_perms():
    Permission.objects.filter(name='').delete()
    Permission.objects.filter(name=None).delete()


def run_perms_initial(csv_file):
    # delete_wrong_perms()
    roles = {}
    dataReader = csv.reader(open(csv_file), delimiter=',', quotechar='"')
    headers = next(dataReader, None)  # skip header files
    for row in dataReader:
        perms_key = row[0].strip()
        codename = '.'.join(perms_key.split('.')[1:])
        content_type_label = perms_key.split('.')[0]

        perm = Permission.objects.filter(content_type__app_label=content_type_label, codename=codename).first()
        if not perm:
            content_type = ContentType.objects.filter(app_label=content_type_label).first()
            if not content_type or not codename:
                continue
            perm, created = Permission.objects.get_or_create(content_type=content_type, codename=codename)
        role_names = [_.strip() for _ in row[1:] if _.strip()]
        for name in role_names:
            role = roles.get(name)
            if not role:
                role, created = Group.objects.get_or_create(name=name)
                roles[name] = role
            if role.permissions.filter(id=perm.id):
                continue
            role.permissions.add(perm)


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument('csv', nargs='+', type=str)

    def handle(self, *args, **options):
        for csv_file in options['csv']:
            run_perms_initial(csv_file)
