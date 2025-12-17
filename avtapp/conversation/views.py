# views.py - Thêm vào file views.py hiện tại
from django.db.models import OuterRef, Subquery, F
from rest_framework import status

from django.db.models import Q, Max, Case, When, Value, CharField
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from contact.models import Contact, normalize_phone, denormalize_phone
from inbox.models import Inbox
from avtapp.schema import schema
from sms.models import Sms
from avtutils.decorators import avt_permission_required
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication
import math
from contact.models import Contact
from conversation.models import Conversation, ConversationMessage

import logging

logger = logging.getLogger(__name__)

# Schema cho API conversations
get_conversations_schemas = {
    'properties': {
        'current': 'current',
        'page_size': 'page_size',
        'search': 'search',
        'phone_sender': 'phone_sender',
        'is_read': 'is_read',
    },
    'required': [],
    'bool_args': [],
    'int_args': ['current', 'page_size'],
    'float_args': [],
}


@csrf_exempt
@schema(schema=get_conversations_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def get_conversations_list(request, params):
    try:
        current_page = int(params.get('current', 1))
        page_size = int(params.get('page_size', 10))
        search = params.get('search', '')
        phone_sender = params.get('phone_sender')
        is_read = params.get('is_read')

        qs = Conversation.objects.all()

        if phone_sender:
            qs = qs.filter(phone_sender=phone_sender)

        if is_read:
            qs = qs.filter(is_read=is_read)

        if search:
            qs = qs.filter(
                Q(sms_sender__icontains=search) |
                Q(phone_sender__icontains=search) |
                Q(last_message_content__icontains=search)
            )

        total = qs.count()
        start = (current_page - 1) * page_size
        end = start + page_size
        conversations = qs.order_by('last_message_type', '-last_message_timestamp')[start:end]

        results = []
        for conv in conversations:
            sms = Sms.objects.filter(
                id=conv.last_message_id).first()
            # print("conv.last_message_id:", conv.last_message_id)
            # print("sms:", sms)
            contact = Contact.objects.filter(phone=conv.sms_sender).first()
            print("contact:", contact)
            results.append({
                "sms_sender": conv.sms_sender,
                "phone_sender": conv.phone_sender,
                "apartment_code": contact.apartment_code if contact else None,
                "contact_name": contact.name if contact else None,
                "is_read": conv.is_read,
                "unread_count": conv.unread_count,
                "last_message": {
                    "content": conv.last_message_content,
                    "timestamp": sms.sent_at if sms and sms.sent_at else conv.last_message_timestamp,
                    "type": conv.last_message_type,
                    "status": sms.status if sms else conv.last_message_status,
                }
            })
        response_data = {
            "message": "Fetch conversations list successfully",
            "meta": {
                "current": current_page,
                "page_size": page_size,
                "pages": math.ceil(total / page_size) if total else 1,
                "total": total,
            },
            "results": results,
        }
        return JsonResponse(response_data, status=200)

    except Exception as e:
        logger.exception(e)
        return JsonResponse({"error": str(e)}, status=500)


# Schema cho API conversation detail
get_conversation_detail_schemas = {
    'properties': {
        'current': 'current',
        'page_size': 'page_size',
        'phone_sender': 'phone_sender',
        'sms_sender': 'sms_sender',
    },
    'required': ['phone_sender', 'sms_sender'],
    'bool_args': [],
    'int_args': ['current', 'page_size'],
    'float_args': [],
}


@csrf_exempt
@schema(schema=get_conversation_detail_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def get_conversation_detail(request, params):
    try:
        current_page = int(params.get('current', 1))
        page_size = int(params.get('page_size', 20))
        phone_sender = params.get('phone_sender')
        sms_sender = params.get('sms_sender')

        conv = Conversation.objects.filter(
            phone_sender=phone_sender,
            sms_sender=sms_sender
        ).first()

        if not conv:
            return JsonResponse({"error": "Conversation not found"}, status=404)

        # --- Đánh dấu tin nhắn là đã đọc ---
        conv.messages.filter(is_read=False).update(is_read=True)
        if not conv.is_read:
            conv.is_read = True
            conv.unread_count = 0
            conv.save(update_fields=["is_read", "updated_at", "unread_count"])

        # Lấy messages
        messages_qs = conv.messages.all().order_by('-timestamp')
        total = messages_qs.count()

        start = (current_page - 1) * page_size
        end = start + page_size

        paginated = []
        for msg in messages_qs[start:end]:
            sms = Sms.objects.filter(
                id=msg.id_code
            ).first()
            if sms:
                print("sms.message:", sms.message)
                print("sms.status:", sms.status)
                # đồng bộ status giữa Sms và ConversationMessage
                if msg.status != sms.status:
                    print("msg.message:", msg.content)
                    print("sms.status:", sms.status)
                    print("Cập nhật status của ConversationMessage")
                    msg.status = sms.status
                    msg.save(update_fields=["status"])

            paginated.append({
                "id": msg.id,
                "content": msg.content,
                "timestamp": sms.sent_at if sms and sms.sent_at else msg.timestamp,
                "type": msg.type,
                "status": sms.status if sms else msg.status,
                "is_read": conv.is_read,
            })

        response_data = {
            "message": "Fetch conversation detail successfully",
            "meta": {
                "current": current_page,
                "page_size": page_size,
                "pages": math.ceil(total / page_size) if total else 1,
                "total": total,
                "phone_sender": conv.phone_sender,
                "sms_sender": conv.sms_sender,
                "is_read": conv.is_read,
                "unread_count": conv.unread_count,
            },
            "results": paginated,
        }
        return JsonResponse(response_data, status=200)

    except Exception as e:
        logger.exception(e)
        return JsonResponse({"error": str(e)}, status=500)


# urls.py - Thêm vào urlpatterns
"""
urlpatterns = [
    # ... existing URLs ...
    
    # API cho danh sách hội thoại
    path('api/v1/conversations/list/', get_conversations_list, name='conversations-list'),
    
    # API cho chi tiết hội thoại
    path('api/v1/conversations/detail/', get_conversation_detail, name='conversation-detail'),
]
"""
