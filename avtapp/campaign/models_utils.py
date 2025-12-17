import uuid

from contact.models import Contact
from sms.models import Sms
from realestate.utils import generate_message_for_contact

from .models import Campaign, CampaignStatus


def campaign_create_sms(campaign):
    sms_logs = []
    for phone in campaign.phone_numbers:
        contact = Contact.objects.filter(phone=phone).first()
        message_text = generate_message_for_contact(message=campaign.message, phone=phone, contact=contact)

        # if contact:
        #     contact.message = message_text
        #     contact.save(update_fields=["message"])

        sms_logs.append(Sms(
            campaign=campaign,
            phone_number=phone,
            sender_phone=campaign.sender_phone,
            message=message_text,
            status='pending',
            sent_at=None,
            request_id=uuid.uuid4().hex
        ))

        if len(sms_logs) > 50:
            Sms.objects.bulk_create(sms_logs)
            sms_logs = []

    Sms.objects.bulk_create(sms_logs)


def campaign_cancel(campaign_id):
    campaign = Campaign.objects.get(id=campaign_id)
    print("campaign:", campaign)
    if campaign.status == CampaignStatus.running:
        campaign.status = CampaignStatus.cancelled
    campaign.cancelled = True
    campaign.save(update_fields=['cancelled', 'status'])
    return campaign
