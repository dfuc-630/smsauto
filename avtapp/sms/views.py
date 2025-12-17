# sms/views.py
from datetime import timedelta
import time
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from jsonschema import ValidationError
import requests
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework import status
from schedule import logger

from campaign.services import CampaignService
from sms.models_enum import SmsStatus
from .models import Sms
from .serializers import CreateSmsSerializer, UpdateSmsSerializer, SmsSerializer
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required
import uuid
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication
from senders.models import Sender
from senders.models_uitls import sender_run_sms
# Schema definitions
create_sms_schemas = {
    'properties': {
        'phone_number': 'phoneNumber',
        'sender_phone': 'senderPhone',
        'message': 'message',
        'status': 'status',
        'campaign_id': 'campaign_id',
        'sent_at': 'sentAt',
    },
    'required': ['phoneNumber', 'senderPhone', 'message'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=create_sms_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['sms.create_sms'])
def create_sms(request, params):
    """Create a new SMS"""
    phone_number = params.get('phone_number')
    sender_phone = params.get('sender_phone')
    message = params.get('message')
    sms_status = params.get('status', 'pending')
    campaign_id = params.get('campaign_id')
    sent_at = params.get('sent_at')
    
    # Validate required fields are handled by schema
    
    # Validate status
    if sms_status not in ['pending', 'sent', 'failed']:
        return JsonResponse({'error': 'Status must be one of: pending, sent, failed'}, status=status.HTTP_400_BAD_REQUEST)
    
    # Validate campaign_id if provided
    if campaign_id:
        try:
            uuid.UUID(campaign_id)
        except ValueError:
            return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Create new SMS
        new_sms = Sms.objects.create(
            campaign_id=campaign_id if campaign_id else None,
            phone_number=phone_number,
            sender_phone=sender_phone,
            status=sms_status,
            message=message,
            sent_at=sent_at if sent_at else None
        )
        
        response_data = {
            'message': 'Create a new sms',
            'data': {
                '_id': str(new_sms.id),
                'createdAt': new_sms.created_at
            }
        }
        
        return JsonResponse(response_data, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

get_sms_list_schemas = {
    'properties': {
        'current': 'current',
        'page_size': 'page_size',
        'search': 'search',
        'status': 'status',
        'campaign_id': 'campaign_id',
        'sender_phone': 'sender_phone',
        'created_from': 'created_from',
        'created_to': 'created_to',
    },
    'required': [],
    'bool_args': [],
    'int_args': ['current', 'page_size'],
    'float_args': [],
}
@csrf_exempt
@schema(schema=get_sms_list_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['sms.get_sms_list'])
def get_all_sms(request, params):
    """Fetch SMS with pagination"""
    try:
        # Get pagination parameters
        current_page = params.get('current', 1)
        page_size = params.get('page_size', 10)
        
        # Get all SMS
        queryset = Sms.objects.all()
        
        # Apply search filters
        search = params.get('search', '')
        if search:
            queryset = queryset.filter(
                Q(phone_number__icontains=search) |
                Q(sender_phone__icontains=search) |
                Q(message__icontains=search)
            )
        
        # Apply status filter
        status_filter = params.get('status', '')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Apply sender_phone filter
        sender_phone = params.get('sender_phone', '')
        if sender_phone:
            queryset = queryset.filter(sender_phone__icontains=sender_phone)
        
        # Apply campaign filter
        campaign_id = params.get('campaign_id', '')
        if campaign_id:
            try:
                uuid.UUID(campaign_id)
                queryset = queryset.filter(campaign_id=campaign_id)
            except ValueError:
                pass
        
        # Apply date range filters
        created_from = params.get('created_from', '')
        created_to = params.get('created_to', '')
        if created_from:
            queryset = queryset.filter(created_at__gte=created_from)
        if created_to:
            queryset = queryset.filter(created_at__lte=created_to)
        
        filtered_queryset = queryset  

        
        # Order by created_at and sent_at descending
        queryset = filtered_queryset.order_by('-created_at', '-sent_at')
        
        # Pagination
        paginator = Paginator(queryset, page_size)
        page_obj = paginator.get_page(current_page)
        
        # Serialize results
        serializer = SmsSerializer(page_obj.object_list, many=True)
        
        # ---- Thống kê tổng số lượng sms theo status ----
        status_counts = filtered_queryset.values("status").annotate(total=Count("id"))
        status_summary = {"sent": 0, "failed": 0, "pending": 0}
        for row in status_counts:
            status_summary[row["status"]] = row["total"]
        
        response_data = {
            'message': 'Fetch sms with pagination',
            'meta': {
                'current': current_page,
                'page_size': page_size,
                'pages': paginator.num_pages,
                'total': paginator.count,
                'status_summary': status_summary   # thêm vào meta
            },
            'results': serializer.data
        }
        
        return JsonResponse(response_data, status=status.HTTP_200_OK)
        
    except ValueError:
        return JsonResponse({'error': 'Invalid pagination parameters'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

get_sms_detail_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @schema(schema=get_sms_detail_schemas)
# @avt_permission_required(perm=['sms.get_sms_detail'])
def get_sms_by_id(request, sms_id):
    """Fetch a SMS by id"""
    # sms_id = params.get('id')
    
    # if not sms_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Validate UUID format
        uuid.UUID(str(sms_id))
    except ValueError:
        return JsonResponse({'error': 'Not found sms'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        sms = Sms.objects.get(id=sms_id)
        serializer = SmsSerializer(sms)
        
        response_data = {
            'message': 'Fetch a sms by id',
            'data': serializer.data
        }
        
        return JsonResponse(response_data, status=status.HTTP_200_OK)
        
    except Sms.DoesNotExist:
        return JsonResponse({'error': 'SMS does not exist.'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

update_sms_schemas = {
    'properties': {
        'phone_number': 'phoneNumber',
        'sender_phone': 'senderPhone',
        'message': 'message',
        'status': 'status',
        'campaign_id': 'campaign_id',
        'sent_at': 'sentAt',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=update_sms_schemas)
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['sms.update_sms'])
def update_sms(request, params):
    """Update a SMS by id"""
    sms_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    if not sms_id:
        return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Validate UUID format
        uuid.UUID(sms_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        sms = Sms.objects.get(id=sms_id)
        
        # Get update data from params
        phone_number = params.get('phone_number')
        sender_phone = params.get('sender_phone')
        message = params.get('message')
        sms_status = params.get('status')
        campaign_id = params.get('campaign_id')
        sent_at = params.get('sent_at')
        
        # Validate status if provided
        if sms_status and sms_status not in ['pending', 'sent', 'failed']:
            return JsonResponse({'error': 'Status must be one of: pending, sent, failed'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate campaign_id if provided
        if campaign_id:
            try:
                uuid.UUID(campaign_id)
            except ValueError:
                return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Update fields
        if phone_number is not None:
            sms.phone_number = phone_number
        if sender_phone is not None:
            sms.sender_phone = sender_phone
        if message is not None:
            sms.message = message
        if sms_status is not None:
            sms.status = sms_status
        if campaign_id is not None:
            sms.campaign_id = campaign_id
        if sent_at is not None:
            sms.sent_at = sent_at
        
        sms.save()
        
        serializer = SmsSerializer(sms)
        response_data = {
            'message': 'Update a sms by id',
            'data': serializer.data
        }
        
        return JsonResponse(response_data, status=status.HTTP_200_OK)
        
    except Sms.DoesNotExist:
        return JsonResponse({'error': 'SMS does not exist.'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

delete_sms_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=delete_sms_schemas)
@api_view(['DELETE'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['sms.delete_sms'])
def delete_sms(request, sms_id):
    """Delete a SMS by id"""
    try:
        # Validate UUID format
        uuid.UUID(sms_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        sms = Sms.objects.get(id=sms_id)
        sms.delete()
        
        response_data = {
            'message': 'Delete a sms by id',
            'data': {'deleted': True}
        }
        
        return JsonResponse(response_data, status=status.HTTP_200_OK)
        
    except Sms.DoesNotExist:
        return JsonResponse({'error': 'SMS does not exist.'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['sms.delete_sms'])
def retry_sms(request, sms_id):
    try:
        # Validate UUID format
        uuid.UUID(sms_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        sms = Sms.objects.get(id=sms_id)
        if sms.status not in ['failed', 'precondition_failed']:
            return JsonResponse({'error': 'Only SMS with status failed, or precondition_failed can be retried.'}, status=status.HTTP_400_BAD_REQUEST)

        last_30s = timezone.now() - timedelta(seconds=60)
        pre_check_fail = None
        if Sms.objects.filter(sender_phone=sms.sender_phone, phone_number=sms.phone_number,
                              created_at__gt=last_30s).exists():
            pre_check_fail = 'send too fast, please wait for 1 minute'
        sender = Sender.objects.filter(phone_number=sms.sender_phone).first()
        if not sender:
            pre_check_fail = 'no active sender'
        if pre_check_fail:
            return JsonResponse({'message': pre_check_fail, 'data': None}, status=status.HTTP_400_BAD_REQUEST)

        # sms.status = 'pending'
        # sms.save(update_fields=['status'])
        result = dict(status=sender_run_sms(sender=sender, next_sms=sms))

        if result['status'] in [SmsStatus.sending, SmsStatus.sent]:
            return JsonResponse({'message': 'Send single SMS successfully', 'data': result}, status=status.HTTP_200_OK)
        # elif result['status'] in [SmsStatus.failed, SmsStatus.precondition_failed]:
        else:
            return JsonResponse({'message': 'SMS failed to sent', 'data': result}, status=status.HTTP_400_BAD_REQUEST)

    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.exception(e)
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)