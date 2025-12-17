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

from . import Job

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent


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


def run_template_initial(csv_file):
    # delete_wrong_perms()
    dataReader = csv.reader(open(csv_file), delimiter=',', quotechar='"')
    # headers = ['key', 'language', 'name', 'text', 'args', 'args_required']
    headers = next(dataReader, None)  # skip header files
    for row in dataReader:
        if len(row) < 5:
            continue
        # template_key = row[0].strip()
        template_lang = row[1].strip()
        template_name = row[2].strip()
        template_text = row[3].strip()
        template_args = ''  # row[4].strip()
        template_args_required = ''  # row[5].strip()
        exists_template = Template.objects.filter(name=template_name, language=template_lang).first()
        if not exists_template:
            Template.objects.get_or_create(name=f'draft@{template_name}', language=template_lang, defaults=dict(
                text=template_text, args=template_args, args_required=template_args_required
            ))
        # logger.info(f'{template_name},{template_lang}: {not (not exists_template)}')


def run_pipeline_config_initial(csv_file):
    # delete_wrong_perms()
    dataReader = csv.reader(open(csv_file), delimiter=',', quotechar='"')
    # headers = ['key', 'language', 'name', 'text', 'args', 'args_required']
    headers = next(dataReader, None)  # skip header files
    for row in dataReader:
        # template_key = row[0].strip()
        if len(row) < 3:
            continue
        pipeline_configuration_name = row[1].strip()
        pipeline_configuration_attributes = row[2].strip()
        exists_object = PiplineConfiguration.objects.filter(name=pipeline_configuration_name).first()
        if not exists_object:
            PiplineConfiguration.objects.get_or_create(name=f'draft@{pipeline_configuration_name}', defaults=dict(
                attributes=json.loads(pipeline_configuration_attributes),
            ))


class Command(BaseCommand):
    def add_arguments(self, parser):
        # parser.add_argument('--csv-perms', nargs='+', type=str)
        parser.add_argument('--csv-perm', type=str)
        parser.add_argument('--csv-template', type=str)

    def handle(self, *args, **options):
        # for csv_file in options.get('--csv-perms', []):
        csv_perm = options.get('--csv-perm', None)
        if not csv_perm:
            csv_perm = os.path.join(BASE_DIR, 'init_data/perms.csv')

        run_perms_initial(csv_perm)

        csv_template = options.get('--csv-template', None)
        if not csv_template:
            csv_template = os.path.join(BASE_DIR, 'init_data/templates.csv')

        run_template_initial(csv_template)

        csv_pipeline_config = options.get('--csv-pipeline-config', None)
        if not csv_pipeline_config:
            csv_pipeline_config = os.path.join(BASE_DIR, 'init_data/pipeline_config.csv')

        run_pipeline_config_initial(csv_pipeline_config)
