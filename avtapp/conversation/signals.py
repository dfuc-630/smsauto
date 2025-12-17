# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from sms.models import Sms
from .models import Conversation
from apputils.telecom import normalize_phone


@receiver(post_save, sender=Sms)
def conversation_add_message(sender, instance, created, **kwargs):
    if created:
        conv, _ = Conversation.objects.get_or_create(
            phone_sender=instance.sender_phone,
            sms_sender=normalize_phone(instance.phone_number)
        )

        conv.add_message(id_code=instance.id, content=instance.message,
                         timestamp=instance.sent_at or instance.created_at,
                         msg_type="outbound", status=instance.status, is_read=False
                         )
