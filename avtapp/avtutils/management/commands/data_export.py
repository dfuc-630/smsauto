import time
from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
from datetime import datetime, timedelta, timezone
from django.contrib.auth.models import Permission, Group, ContentType
import logging
import csv, io, os, json
from pathlib import Path
from avtutils.models import Template, PiplineConfiguration

from . import Job

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent


def perm_name(obj):
    ct = obj.content_type.app_label
    name = obj.codename
    return "%s.%s" % (ct, name)


def write_csv(csv_file, data, headers, sort=False):
    data_keys = sorted(data.keys())
    with open(csv_file, 'w', newline='', encoding="utf-8") as f:
        # create the csv writer
        writer = csv.writer(f, delimiter=',', quotechar='"', quoting=csv.QUOTE_MINIMAL)
        # write a row to the csv file
        writer.writerow(headers)
        for key in data_keys:
            d = [key] + (sorted(data[key]) if sort else data[key])
            if not d:
                continue
            writer.writerow(d)


def run_export_perms(csv_file):
    roles = Group.objects.filter(name__startswith='role')
    perms = {}
    for role in roles:
        for p in role.permissions.all():
            perm_key = perm_name(p)
            if not perms.get(perm_key):
                perms[perm_key] = []
            perms[perm_key].append(role.name)
    num_role = max(len(_) for _ in perms.values()) if len(perms) > 0 else 0
    headers = ['perms'] + ['roles'] * (num_role + 1)
    write_csv(csv_file=csv_file, data=perms, headers=headers, sort=True)


def run_export_template(csv_file):
    headers = ['key', 'language', 'name', 'text', 'args', 'args_required']
    all_templates = Template.objects.filter()
    templates = {}
    for template in all_templates:
        template_key = f'{template.language}#{template.name}'
        templates[template_key] = [template.language, template.name, template.text, template.args,
                                   template.args_required]
    write_csv(csv_file=csv_file, data=templates, headers=headers)


def run_export_pipeline_config(csv_file):
    headers = ['key', 'name', 'attributes']
    all_pipeline_configurations = PiplineConfiguration.objects.filter()
    pineline_configurations = {}
    for pipeline_configuration in all_pipeline_configurations:
        object_key = f'{pipeline_configuration.name}'
        pineline_configurations[object_key] = [pipeline_configuration.name,
                                               json.dumps(pipeline_configuration.attributes)]
    write_csv(csv_file=csv_file, data=pineline_configurations, headers=headers)


class Command(BaseCommand):
    def add_arguments(self, parser):
        def add_arguments(self, parser):
            # parser.add_argument('--csv-perms', nargs='+', type=str)
            parser.add_argument('--csv-perm', type=str)
            parser.add_argument('--csv-template', type=str)
            parser.add_argument('--csv-pipeline-config', type=str)

    def handle(self, *args, **options):
        csv_perm = options.get('--csv-perm', None)
        if not csv_perm:
            csv_perm = os.path.join(BASE_DIR, 'init_data/perms.csv')

        run_export_perms(csv_perm)

        csv_template = options.get('--csv-template', None)
        if not csv_template:
            csv_template = os.path.join(BASE_DIR, 'init_data/templates.csv')

        run_export_template(csv_template)

        csv_pipeline_config = options.get('--csv-pipeline-config', None)
        if not csv_pipeline_config:
            csv_pipeline_config = os.path.join(BASE_DIR, 'init_data/pipeline_config.csv')

        run_export_pipeline_config(csv_pipeline_config)
