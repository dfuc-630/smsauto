# import time
# from django.conf import settings
# from django.core.management.base import BaseCommand, no_translations
# from datetime import datetime, timedelta, timezone
# from account.models import Account
# from contact.models import Contact
# from customer.models import Customer
# from campaign.models import Campaign, EmailCampaign, EmailCampStatus
# from parent_campaign.models import StandardCampaign
# from engagement.models_enum import ChannelType
# import logging
#
# import os
#
# from . import Job
#
# logger = logging.getLogger(__name__)
#
#
# def migrate_campaign():
#     Campaign.objects.filter().update(channel=ChannelType.whatsApp)
#     EmailCampaign.objects.filter().update(channel=ChannelType.email)
#     EmailCampaign.objects.filter(status='').update(status=EmailCampStatus.draft)
#     # EmailCampaign.objects.filter(status__is_null=True).update(status=EmailCampStatus.draft)
#     StandardCampaign.objects.filter().update(channels=ChannelType.whatsApp_rpa)
#
#
# def migrate_account():
#     while True:
#         account = Account.objects.filter(mobile=None).first()
#         if not account:
#             break
#         account.mobile = str(account.mobile_number)
#         account.save()
#
#     while True:
#         contact = Contact.objects.filter(mobile=None).first()
#         if not contact:
#             break
#         contact.mobile = str(contact.mobile_number)
#         contact.save()
#
#     while True:
#         customer = Customer.objects.filter(mobile=None).first()
#         if not customer:
#             break
#         customer.mobile = str(customer.mobile_number)
#         customer.save()
#
#     return True
#
#
# class Command(BaseCommand):
#     def add_arguments(self, parser):
#         pass
#
#     def handle(self, *args, **options):
#         # ...
#         # next_send_all_messages = datetime.now(timezone.utc)
#         migrate_campaign()
#         migrate_account()
#         # while True:
#         #     if datetime.now(timezone.utc) > next_send_all_messages:
#         #         next_send_all_messages = datetime.now(timezone.utc) + timedelta(seconds=30)
#         #         print(f"{datetime.now(timezone.utc)}: START send_all_messages")
#         #         send_all_messages()
#         #         print(f"{datetime.now(timezone.utc)}: FINISH send_all_messages")
#         #
#         #     time.sleep(1)
