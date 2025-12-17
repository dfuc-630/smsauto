from django.shortcuts import render
from django.db.models import OuterRef, Subquery, F
from rest_framework import status
from django.db.models import Q, Max, Case, When, Value, CharField, Count
from django.db.models.functions import Coalesce, TruncDate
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
from conversation.models import Conversation, ConversationMessage
from django.utils.timezone import now, make_aware
from datetime import timedelta, datetime, time
# Create your views here.

dashboard_schemas = {
    'properties': {
        'filter': 'filter',
        'current': 'current',
        'page_size': 'page_size',
        'phone_sender': 'phone_sender',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=dashboard_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def dashboard_view(request, params):
    try:
        filter_type = params.get("filter", None)
        phone_sender = params.get("phone_sender", None)
        today = now().date()
        start_date = None
        if filter_type == "today":
            start_date = today
        elif filter_type == "week":
            start_date = today - timedelta(days=today.weekday())
        elif filter_type == "month":
            start_date = today.replace(day=1)
        sms_qs = Sms.objects.all()
        inbox_qs = Inbox.objects.all()
        contact_qs = Contact.objects.all()
        if start_date:
            # use datetime range (gte / lt) to leverage DB index instead of __date lookups
            start_dt = make_aware(datetime.combine(start_date, time.min))
            sms_qs = sms_qs.filter(created_at__gte=start_dt)
            inbox_qs = inbox_qs.filter(created_at__gte=start_dt)
            contact_qs = contact_qs.filter(created_at__gte=start_dt)
        if phone_sender:
            sms_qs = sms_qs.filter(sender_phone=phone_sender)
            inbox_qs = inbox_qs.filter(received_phone=phone_sender)
        sms_agg = sms_qs.aggregate(
            total=Count('id'),
            success=Count('id', filter=Q(status="sent")),
            failed=Count('id', filter=Q(status="failed")),
            pending=Count('id', filter=Q(status="pending")),
        )
        inbox_total = inbox_qs.count()
        total_contacts = contact_qs.distinct().count()

        total_sms = sms_agg.get('total') or 0
        success_count = sms_agg.get('success') or 0
        failed_count = sms_agg.get('failed') or 0
        pending_count = sms_agg.get('pending') or 0

        success_rate = success_count / total_sms * 100 if total_sms > 0 else 0

        data = {
            'total_sms': total_sms,
            'total_inbox': inbox_total,
            'total_contacts': total_contacts,
            'success_rate': success_rate,
            'status_message': {
                'success': success_count,
                'failed': failed_count,
                'pending': pending_count,
            }
        }
        return JsonResponse({'data': data}, status=status.HTTP_200_OK)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
dashboard_week_schemas = {
    'properties': {
        'phone_sender': 'phone_sender',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=dashboard_week_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def dashboard_week_view(request, params):
    try:
        phone_sender = params.get("phone_sender", None)
        today = now().date()
        start_date = today - timedelta(days=6)
        end_date = today
        start_dt = make_aware(datetime.combine(start_date, time.min))
        end_dt_exclusive = make_aware(datetime.combine(end_date + timedelta(days=1), time.min))
        sms_qs = Sms.objects.filter(created_at__gte=start_dt, created_at__lt=end_dt_exclusive)
        inbox_qs = Inbox.objects.filter(created_at__gte=start_dt, created_at__lt=end_dt_exclusive)
        if phone_sender:
            sms_qs = sms_qs.filter(sender_phone=phone_sender)
            inbox_qs = inbox_qs.filter(received_phone=phone_sender)
        daily_data = []
        for i in range(7):
            day = start_date + timedelta(days=i)
            day_start = make_aware(datetime.combine(day, time.min))
            day_end = day_start + timedelta(days=1)
            sent_count = sms_qs.filter(created_at__gte=day_start, created_at__lt=day_end, status="sent").count()
            received_count = inbox_qs.filter(created_at__gte=day_start, created_at__lt=day_end).count()
            total = sent_count + received_count
            weekday_num = day.weekday()  # 0=Mon … 6=Sun
            day_name = "CN" if weekday_num == 6 else f"Th {weekday_num+2}"
            formatted_day = day.strftime("%d/%m")
            daily_data.append({
                "date": str(day),
                "day_name": f"{day_name}, {formatted_day}",
                "total": total,
                "sent": sent_count,
                "received": received_count,
            })
        return JsonResponse({'data': daily_data}, status=status.HTTP_200_OK)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    
dashboard_phonenumber_schemas = {
    'properties': {
        'filter': 'filter',
        'phone_sender': 'phone_sender',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=dashboard_phonenumber_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def dashboard_phonenumber_view(request, params):
    try:
        current_page = int(request.GET.get('current', 1))
        print("Current page:", current_page)
        page_size = int(request.GET.get('page_size', 10))
        filter_type = request.GET.get("filter", None)
        phone_sender = request.GET.get("phone_sender", None)
        today = now().date()
        start_date = None
        if filter_type == "today":
            start_date = today
        elif filter_type == "week":
            start_date = today - timedelta(days=today.weekday())
        elif filter_type == "month":
            start_date = today.replace(day=1)
        conversation_qs = Conversation.objects.all()
        if start_date:
            start_dt = make_aware(datetime.combine(start_date, time.min))
            conversation_qs = conversation_qs.filter(last_message_timestamp__gte=start_dt)
        if phone_sender:
            conversation_qs = conversation_qs.filter(phone_sender=phone_sender)
        stats = (
            ConversationMessage.objects
            .filter(conversation__in = conversation_qs)
            .values("conversation_id", "conversation__sms_sender")
            .annotate(
                out_bound_count = Count("id", filter=Q(type="outbound")),
                in_bound_count = Count("id", filter=Q(type="inbound")),
                total = Count("id"),
                last_active = Max("timestamp")
            )
            .order_by('-last_active')
        )
        start = (current_page - 1) * page_size
        end = start + page_size
        stats_page = list(stats[start:end])
        return JsonResponse({
            "results": stats_page,
            "meta": {
                "current": current_page,
                "page_size": page_size,
                "total": stats.count(),
            }
        }, status=status.HTTP_200_OK)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)