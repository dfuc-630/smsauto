import json
import time
from ipaddress import _BaseAddress

from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
import logging
import csv, io, os, re
from django.db.models import Q
from django.db.models.functions import Trim
from django.core.cache import cache, caches
from io import StringIO, BytesIO
from openpyxl import load_workbook

from apputils.telecom import detect_carrier, denormalize_phone, normalize_phone
from contact.models import ContactFile, Contact
from realestate.utils import get_hash
from realestate.models import ContactFileHeader, Customer, PhoneNumber, EmailAddress
from realestate.models_enum import CustomerField
from collections import Counter
from django_redis import get_redis_connection

logger = logging.getLogger(__name__)

a_day = 24 * 60 * 60

redis_client = get_redis_connection('default')
# phone_pattern = r'\+?\d[\d\s\-\(\)\.]{7,}\d'
phone_pattern = r'\+?\d[\d\s\-\(\)]*\d'
phone_pattern_0space = r'\+?\d[\d\-\(\)]*\d'


def cache_contact_line(data_key, line_idx, data):
    if data:
        line_data_key = f'{data_key}_{line_idx}_data'
        cache.set(line_data_key, data, timeout=a_day)
        redis_client.lpush(data_key, line_data_key)
        return True
    return None


def process_csv_file(upload_file):
    data_key = f'upload_file__{upload_file.name}'
    with upload_file.open("r") as f:
        content = f.read().decode('utf-8-sig')
        csv_reader = csv.DictReader(StringIO(content))
        line_idx = 0
        for row in csv_reader:
            line_idx += 1
            cache_contact_line(data_key, line_idx, row)
    return data_key


def process_exel_file(upload_file, sheet_name=None):
    wb = load_workbook(upload_file.path, data_only=True)
    ws = wb[sheet_name] if sheet_name else wb.active

    # Build a lookup table of merged cell ranges
    merged_lookup = {}
    for merged_range in ws.merged_cells.ranges:
        top_left = merged_range.min_row, merged_range.min_col
        value = ws.cell(*top_left).value
        for row in range(merged_range.min_row, merged_range.max_row + 1):
            for col in range(merged_range.min_col, merged_range.max_col + 1):
                merged_lookup[(row, col)] = value

    # Get the header row
    header_row = next(ws.iter_rows(values_only=True))
    headers = [cell for cell in header_row]

    # Iterate over the remaining rows
    line_idx = 0
    data_key = f'upload_file__{upload_file.name}'
    for row in ws.iter_rows(values_only=False):
        line_idx += 1
        if not row:
            continue
        if header_row and row and [cell.value for cell in row] == headers:
            header_row = None
            continue

        cache_contact_line(data_key, line_idx,
                           dict(zip(headers, [merged_lookup.get((cell.row, cell.column), cell.value) for cell in row])))

    wb.close()
    return data_key


def get_norm_headers(line_data):
    header_full = ','.join([_ for _ in line_data])
    header_full_sorted = ','.join(sorted([_ for _ in line_data]))
    header_hash = get_hash(header_full_sorted)
    headers = ContactFileHeader.objects.filter(header_hash=header_hash, verified=True)

    headers_dict = {header.header: header.key for header in headers}
    if not headers_dict:
        for header in line_data:
            ContactFileHeader.objects.get_or_create(
                header=header, header_hash=header_hash,
                defaults=dict(header_full=header_full)
            )
        return None
    try:
        header_2_key = {_: headers_dict[_] for _ in line_data}
    except:
        return None
    return header_2_key


def create_customer(contact_data, new_file, phone, phones, email, emails):
    customer_property = contact_data.get(CustomerField.property)
    customer_title = contact_data.get(CustomerField.title)
    customer_resident_role = contact_data.get(CustomerField.resident_role)
    customer_name = contact_data.get(CustomerField.name)
    if not customer_name and not phone and not email:
        return None
    if not customer_name:
        customer_name = 'unknown'
    c = Customer.objects.filter(name=customer_name, phone=phone, property=customer_property,
                                contact_file=new_file).first()
    # c has been process well => Not that add new_file is the last step
    # cc = c.contact
    # if cc:
    #     cc.building, cc.floor, cc.house_address = None, None, None
    #     cc.save()  # reset apartment_code

    if c and c.contact and c.contact.apartment_code:
        return c
    c = Customer.objects.filter(name=customer_name, phone=phone, property=customer_property).first()
    if not c:
        c, created = Customer.objects.get_or_create(
            name=customer_name, phone=phone, property=customer_property,
            defaults=dict(
                email=email,
                title=customer_title,
                resident_role=customer_resident_role
            ))
    exists_phones = PhoneNumber.objects.filter(customer=c, full_number__in=phones).values_list('full_number', flat=True)
    new_customer_phones = [PhoneNumber.objects.get_or_create(
        customer=c, phone=_, defaults=dict(full_number=denormalize_phone(_))) for _ in phones if _ not in exists_phones]

    exists_email = EmailAddress.objects.filter(customer=c, email__in=phones).values_list('email', flat=True)
    new_customer_emails = [EmailAddress.objects.get_or_create(
        customer=c, email=_, defaults=dict(email_name=customer_name)) for _ in emails if _ not in exists_email]

    logger.info(
        f'Worker-create_customer: customer {c} has created {len(new_customer_phones)} phones and {len(new_customer_emails)} email')

    if c and c.phone:
        contact_phone = normalize_phone(c.phone)
        # Contact.objects.filter(name=c.name, phone=contact_phone, customer__isnull=True).delete()
        contact = Contact.objects.filter(name=c.name, phone=contact_phone, customer=c).first()
        if not contact:
            contact = Contact.objects.filter(name=c.name, phone=contact_phone).first()
        if not contact:  # contact is not exists or match to a different customer
            contact = Contact.objects.create(name=c.name, phone=contact_phone, customer=c,
                                             apartment_code=customer_property)
        contact_customer = getattr(contact, 'customer', None)
        if not contact_customer:
            c.contact = contact
            c.save(update_fields=['contact'])
        if contact_customer == c:
            if not contact.apartment_code:
                contact.apartment_code = customer_property
                contact.save()
            # raise
        else:
            pass
    if c:
        c.owner.add(new_file.owner)
        c.contact_file.add(new_file)
        return c

    return None


def split_n_norm(str_list, delimiters=r"[,;]+", pattern=None):
    if pattern:
        return [_.strip(' "\'').lower() for line in str_list if line for _ in re.findall(pattern, line)]
    return [_.strip(' "\'').lower() for line in str_list if line for _ in re.split(delimiters, line)]


def split_list_data(str_list, pattern=None):
    eles = split_n_norm(str_list, pattern=pattern)
    norm_eles = [_ for _ in eles if _]
    if not norm_eles:
        return None, []
    counter = Counter(norm_eles)
    max_key = max(counter, key=lambda x: (counter[x], -eles.index(x)))
    return max_key, counter.keys()


def process_contact_line_by_line(data_key, new_file):
    header_full, header_hash, header_2_key = None, None, {}
    while True:
        line_key = redis_client.rpop(data_key)
        if not line_key:
            break
        line_data = cache.get(line_key.decode("utf-8"))
        if not line_data:
            continue
        if all(key == value for key, value in line_data.items()):
            continue

        if not header_hash:
            header_2_key = get_norm_headers(line_data)
            if not header_2_key:
                raise Exception('header_are_not_ready')
                # return False
        norm_data = {header_2_key.get(k): line_data[k] for k in line_data}
        if not norm_data:
            continue

        phone, phones = split_list_data([line_data[_] for _ in line_data if header_2_key[_] == CustomerField.phone],
                                        pattern=phone_pattern)
        if any(len(_) > 20 for _ in phones):
            phone, phones = split_list_data([line_data[_] for _ in line_data if header_2_key[_] == CustomerField.phone],
                                            pattern=phone_pattern_0space)
        phone, phones = denormalize_phone(phone), [denormalize_phone(_) for _ in phones]
        email, emails = split_list_data([line_data[_] for _ in line_data if header_2_key[_] == CustomerField.email])

        try:
            customer = create_customer(norm_data, new_file, phone, phones, email, emails)
            logger.warn(f'WORKER-created_customer: {customer} - Remain: {redis_client.llen(data_key)}')
        except Exception as e:
            logger.exception(e)
            raise e

        if not customer:
            continue
    return True


def process_imported_contact_file():
    new_file = ContactFile.objects.filter(processed=False).annotate(error_clean=Trim('error')).filter(
        Q(error_clean__isnull=True) | Q(error_clean__exact='')).first()
    # logger.info(f'WORKER-process_imported_contact_file: {new_file}')
    try:
        if not new_file:
            return False

        upload_file = new_file.upload_file.file

        if upload_file.name.lower().endswith('.csv'):
            data_key = process_csv_file(upload_file)
        elif upload_file.name.lower().endswith(('.xlsx', '.xls')):
            data_key = process_exel_file(upload_file)
        else:
            new_file.error = 'wrong supported format (CSV, XLS, XLSX)'
            new_file.save(update_fields=['error'])
            return True

        new_customer = process_contact_line_by_line(data_key, new_file)

        new_file.processed = True
        new_file.save(update_fields=['processed'])
    except Exception as e:
        new_file.error = f'{e}'
        new_file.save(update_fields=['error'])
        logger.exception(e)
        return None

    return new_customer


class Command(BaseCommand):
    help = 'Process contact file into contact infro'

    def handle(self, *args, **options):
        while True:
            if process_imported_contact_file():
                continue
            time.sleep(1)
