import json
import time

from django.conf import settings
from django.core.management.base import BaseCommand, no_translations
import logging
import csv, io, os, re
from django.db.models import Q, F

from contact.models import ContactFile, Contact

from apputils.telecom import detect_carrier, denormalize_phone, normalize_phone
from realestate.models import ContactFileHeader, Customer, PhoneNumber, EmailAddress, PhoneTag
from realestate.models_enum import CustomerField

from ...models import CustomerPhoneTranslate

logger = logging.getLogger(__name__)


def update_all_phone_tag():
    Customer.objects.filter(valid=False).exclude(contact__isnull=True).update(valid=True)
    # set tag main_number
    main_number_tag, _ = PhoneTag.objects.get_or_create(slug='main_number')
    for cus in Customer.objects.filter(valid=True).exclude(Q(phone__isnull=True) | Q(phone__exact='')).exclude(
            phonenumber__tags=main_number_tag).iterator(chunk_size=100):
        pn = PhoneNumber.objects.filter(customer=cus, phone=cus.phone).first()
        pn.tags.add(main_number_tag)
    # set tag as carrier
    # carrier_tag = PhoneTag.objects.get_or_create(slug='main_number')
    carrier_category = 'carrier'
    carrier_tags = {}
    for pn in PhoneNumber.objects.filter().exclude(tags__category=carrier_category):
        carrier = detect_carrier(pn.phone)
        if not carrier_tags.get(carrier):
            carrier_tags[carrier], _ = PhoneTag.objects.get_or_create(slug=carrier, category=carrier_category)
        pn.tags.add(carrier_tags[carrier])
    return True


def process_transform_customer():
    new_transform = CustomerPhoneTranslate.objects.filter(processed=False, has_error=False).first()
    # logger.info(f'WORKER-process_transform_customer: {new_transform}')
    try:
        if not new_transform:
            return False
        new_transform.has_error = True
        new_transform.error = 'Worker is processing'
        new_transform.save(update_fields=['has_error', 'error'])

        if new_transform.update_tag:
            update_all_phone_tag()

        first_tag = PhoneTag.objects.filter(slug=new_transform.first_tag).first()
        if not first_tag:
            raise Exception('Tag {new_transform.first_tag} is not found')

        # customers = Customer.objects.filter(phonenumber__phone=F('phone')).exclude(phonenumber__tags=first_tag).filter(
        #     valid=True)
        customers = Customer.objects.filter(valid=True,
                                            phonenumber__in=PhoneNumber.objects.filter(tags=first_tag).exclude(
                                                customer__phone=F('phone')))

        for cus in customers.iterator(chunk_size=100):
            cus_phone = cus.phonenumber_set.filter(tags=first_tag).first()
            if not cus_phone:
                continue
            cus.phone = cus_phone.phone
            cus.save(update_fields=['phone', 'phone_carrier'])
            contact = cus.contact
            contact.phone = cus_phone.phone
            contact.carrier = detect_carrier(cus_phone.phone)
            contact.save(update_fields=['phone', 'carrier'])

    except Exception as e:
        new_transform.has_error = True
        new_transform.error = f'{e}'
        new_transform.save(update_fields=['error'])
        logger.exception(e)
        return None

    new_transform.has_error = False
    new_transform.error = ''
    new_transform.processed = True
    new_transform.save(update_fields=['processed', 'has_error', 'error'])
    return new_transform


class Command(BaseCommand):
    help = 'Process contact file into contact infro'

    def handle(self, *args, **options):
        while True:
            if process_transform_customer():
                continue
            time.sleep(1)
