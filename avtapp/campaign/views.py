# campaign/views.py
from datetime import timedelta
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.paginator import Paginator
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.exceptions import ValidationError
from rest_framework import status
from campaign.models_enum import CWorkerStatus
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required
import uuid
import json
from django.utils import timezone
from .models import Campaign, CampaignStatus, CampaignWorker
from .serializers import (
    CreateCampaignSerializer,
    UpdateCampaignSerializer,
    SendSingleSMSSerializer,
    CheckBalanceSerializer,
    CampaignResponseSerializer
)
from .services import CampaignService
import pandas as pd
import tempfile
from django.core.files.uploadedfile import InMemoryUploadedFile
from io import BytesIO
from contact.models import Contact
from django.http import HttpResponse, JsonResponse
from django.utils.encoding import smart_str
import csv
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication
from sms.models import Sms, SmsStatus
from prospectlist.models import ProspectList
from senders.models import Sender
from senders.models_uitls import sender_run_sms, sender_check_balance
from .models_utils import campaign_cancel
import logging

logger = logging.getLogger(__name__)

# Schema definitions
create_campaign_schemas = {
    'properties': {
        'name': 'name',
        'description': 'description',
        'status': 'status',
        'sender_id': 'senderId',
        'message_template': 'messageTemplate',
        'scheduled_at': 'scheduledAt',
    },
    'required': ['name', 'description', 'senderId', 'messageTemplate'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=create_campaign_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
##@avt_permission_required(perm=['campaign.create_campaign'])
def create_campaign(request, params):
    """Create a new campaign"""
    serializer = CreateCampaignSerializer(data=params)
    if serializer.is_valid():
        try:
            campaign = Campaign.objects.create(**serializer.validated_data)
            return JsonResponse({
                'message': 'Create a new campaign',
                'data': {
                    '_id': str(campaign.id),
                    'createdAt': campaign.created_at.isoformat()
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

    return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)


upload_campaign_schemas = {
    'properties': {
        'name': 'name',
        'sender_phone': 'sender_phone',
        'status': 'status',
        'delay_ms': 'delay_ms',
        'message': 'message',
        'stop_when_failed': 'stop_when_failed',
        'continue_when_failed': 'continue_when_failed',
        'scheduled_at': 'scheduled_at',
        'allowed_carrier': 'allowed_carrier',
    },
    'required': ['name', 'sender_phone', 'delay_ms', 'message', 'status'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=upload_campaign_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.upload_campaign'])
def upload_campaign(request, params):
    """Upload CSV/Excel and create campaign (lọc trùng phone trước khi tạo)"""
    serializer = CreateCampaignSerializer(data=params)
    if not serializer.is_valid():
        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    file = request.FILES.get('file')
    if not file:
        return JsonResponse({'error': 'File is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        # Đọc file CSV/Excel thành DataFrame
        if file.name.endswith(".csv"):
            df = pd.read_csv(file, dtype=str)  # đọc tất cả là string để giữ số 0 đầu
            ext = ".csv"
            mime = "text/csv"
        else:
            df = pd.read_excel(file, dtype=str)
            ext = ".xlsx"
            mime = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

        # Chuẩn hóa cột phone (giả sử tên cột là "phone")
        if "phone" not in df.columns:
            return JsonResponse({'error': 'File must contain \"phone\" column'}, status=status.HTTP_400_BAD_REQUEST)

        # Bỏ null hoặc rỗng phone
        df = df[df["phone"].notnull()]
        df["phone"] = df["phone"].astype(str).str.strip()
        df = df[df["phone"] != ""]

        # Loại bỏ trùng số điện thoại
        df = df.drop_duplicates(subset=["phone"])

        # Xuất lại đúng định dạng gốc
        buffer = BytesIO()
        if ext == ".csv":
            df.to_csv(buffer, index=False)
        else:
            df.to_excel(buffer, index=False)
        buffer.seek(0)

        # Bọc file thành InMemoryUploadedFile
        cleaned_file = InMemoryUploadedFile(
            buffer,  # file
            field_name=None,  # không cần nếu gọi thủ công
            name=f"cleaned_upload{ext}",
            content_type=mime,
            size=buffer.getbuffer().nbytes,
            charset=None
        )

        # Gọi service với file đã được làm sạch
        campaign = CampaignService.create_campaign_with_file(
            serializer.validated_data,
            cleaned_file
        )

        return JsonResponse({
            'message': 'Upload campaign with file',
            'data': {
                '_id': str(campaign.id),
                'createdAt': campaign.created_at.isoformat()
            }
        }, status=status.HTTP_201_CREATED)

    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


send_single_sms_schemas = {
    'properties': {
        'phone': 'phone',
        'message': 'message',
        'sender_phone': 'sender_phone',
    },
    'required': ['phone', 'message', 'sender_phone'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=send_single_sms_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.send_sms'])
def send_single_sms(request, params):
    """Gửi SMS thành công"""
    try:
        phone = params.get('phone')
        message = params.get('message')
        sender_phone = params.get('sender_phone')
        normalized_phone = CampaignService.normalize_phone(phone)
        last_30s = timezone.now() - timedelta(seconds=60)

        pre_check_fail = None
        if Sms.objects.filter(sender_phone=sender_phone, phone_number=normalized_phone,
                              created_at__gt=last_30s).exists():
            pre_check_fail = 'send too fast, please wait for 1 minute'
        sender = Sender.objects.filter(phone_number=sender_phone, is_active=True).first()
        if not sender:
            pre_check_fail = 'no active sender'
        if pre_check_fail:
            return JsonResponse({'message': pre_check_fail, 'data': None}, status=status.HTTP_400_BAD_REQUEST)

        next_sms = Sms.objects.create(sender_phone=sender_phone, phone_number=normalized_phone, message=message,
                                      pic=request.user)
        result = dict(status=sender_run_sms(sender=sender, next_sms=next_sms))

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


check_balance_schemas = {
    'properties': {
        'sender_phone': 'sender_phone',
    },
    'required': ['sender_phone'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=check_balance_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.check_balance'])
def check_balance(request, params):
    """Số dư của tài khoản"""
    try:
        balance_data = sender_check_balance(params.get('sender_phone'))
        return JsonResponse({'message': 'Check balance successfully', 'data': {'balance': balance_data}},
                            status=status.HTTP_200_OK)
    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


get_campaign_list_schemas = {
    'properties': {
        'current': 'current',
        'page_size': 'page_size',
        'name': 'name',
        'status': 'status',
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
@schema(schema=get_campaign_list_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.get_campaigns'])
def get_campaigns(request, params):
    """Fetch campaign with pagination"""
    try:
        current_page = params.get('current', 1)
        page_size = params.get('page_size', 10)

        campaigns = Campaign.objects.all().order_by('-created_at')

        # Apply filters if needed
        name = params.get('name', '')
        if name:
            campaigns = campaigns.filter(name__icontains=name)

        status_filter = params.get('status', '')
        if status_filter:
            campaigns = campaigns.filter(status=status_filter)

        # Apply date range filters
        created_from = params.get('created_from', '')
        created_to = params.get('created_to', '')
        sender_phone = params.get('sender_phone', '')
        if created_from:
            campaigns = campaigns.filter(created_at__gte=created_from)
        if created_to:
            campaigns = campaigns.filter(created_at__lte=created_to)

        if sender_phone:
            campaigns = campaigns.filter(sender_phone__icontains=sender_phone)
        paginator = Paginator(campaigns, page_size)
        page_obj = paginator.get_page(current_page)

        return JsonResponse({
            'message': 'Fetch campaign with pagination',
            'meta': {
                'current': current_page,
                'page_size': page_size,
                'pages': paginator.num_pages,
                'total': paginator.count,
            },
            'results': [campaign.to_dict() for campaign in page_obj]
        }, status=status.HTTP_200_OK)

    except ValueError as e:
        return JsonResponse({'error': 'Invalid pagination parameters'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


get_campaign_detail_schemas = {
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
# @schema(schema=get_campaign_detail_schemas)
# @avt_permission_required(perm=['campaign.get_campaign'])
def get_campaign_by_id(request, campaign_id):
    """Fetch a campaign by id"""
    # campaign_id = params.get('id')

    # if not campaign_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        uuid.UUID(str(campaign_id))  # Validate UUID format
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign = Campaign.objects.get(id=campaign_id)
        return JsonResponse({
            'message': 'Fetch a campaign by id',
            'data': campaign.to_dict()
        }, status=status.HTTP_200_OK)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


update_campaign_schemas = {
    'properties': {
        'name': 'name',
        'description': 'description',
        'status': 'status',
        'sender_id': 'senderId',
        'message_template': 'messageTemplate',
        'scheduled_at': 'scheduledAt',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=update_campaign_schemas)
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.update_campaign'])
def update_campaign(request, params):
    """Update campaign"""
    campaign_id = request.resolver_match.kwargs.get('id')  # From URL parameter

    if not campaign_id:
        return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        uuid.UUID(campaign_id)  # Validate UUID format
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign = Campaign.objects.get(id=campaign_id)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)

    try:
        serializer = UpdateCampaignSerializer(campaign, data=params, partial=True)
        if serializer.is_valid():
            updated_campaign = serializer.save()
            return JsonResponse({
                'message': 'Update a campaign by id',
                'data': updated_campaign.to_dict()
            }, status=status.HTTP_200_OK)

        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


delete_campaign_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@schema(schema=delete_campaign_schemas)
@api_view(['DELETE'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['campaign.delete_campaign'])
def delete_campaign(request, campaign_id):
    """Delete a campaign by id"""
    try:
        # Validate UUID format
        uuid.UUID(campaign_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign_cancel(campaign_id)
        # campaign = Campaign.objects.get(id=campaign_id)
        # campaign.delete()
        return JsonResponse({'message': 'Delete a campaign by id', 'data': {'deleted': True}},
                            status=status.HTTP_200_OK)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def export_campaign(request, campaign_id):
    # Validate UUID
    try:
        uuid.UUID(str(campaign_id))
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign = Campaign.objects.get(id=campaign_id)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    # Tạo response với content-type CSV
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="campaign_{campaign_id}.csv"'

    writer = csv.writer(response)
    # Ghi header
    writer.writerow([
        smart_str("phone"),
        smart_str("Tin nhắn"),
        smart_str("Trạng thái"),
        smart_str("Thời gian gửi"),
    ])

    # Lặp qua danh sách phone_numbers trong campaign
    for phone in campaign.phone_numbers:
        try:
            contact = Contact.objects.filter(phone=phone).first()
            message = contact.message if contact else ""
            sms_log = Sms.objects.filter(phone_number=phone, campaign=campaign).first()
        except Contact.DoesNotExist:
            message = ""

        writer.writerow([
            smart_str(phone),
            smart_str(message),
            smart_str(sms_log.status),
            smart_str(sms_log.sent_at),
        ])

    return response


@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
# @permission_classes([IsAuthenticated])
def retry_campaign(request, campaign_id):
    # Validate UUID
    try:
        uuid.UUID(str(campaign_id))
        print("campaign_id:", campaign_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign = Campaign.objects.get(id=campaign_id)
        print("campaign:", campaign)
    except Campaign.DoesNotExist:
        return JsonResponse({'error': 'Campaign not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    try:
        if campaign.status not in [CampaignStatus.done, CampaignStatus.failed, CampaignStatus.cancelled]:
            return JsonResponse({'error': 'Campaign cannot be retried in its current status'}, status=status.HTTP_400_BAD_REQUEST)

        CampaignWorker.objects.filter(campaign=campaign).update(status=CWorkerStatus.retry)
        return JsonResponse({
            'message': 'Retry campaign successfully',
        }, status=status.HTTP_200_OK)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
# @permission_classes([IsAuthenticated])
def cancel_campaign(request, campaign_id):
    try:
        uuid.UUID(str(campaign_id))
        print("campaign_id:", campaign_id)
    except ValueError:
        return JsonResponse({'error': 'Invalid campaign ID format'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        campaign_cancel(campaign_id)
        return JsonResponse({'message': 'Cancel campaign successfully', 'data': {'cancelled': True}},
                            status=status.HTTP_200_OK)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


suggest_create_campaign_schemas = {
    'properties': {
        'name': 'name',
        'sender_phone': 'sender_phone',
        'status': 'status',
        'delay_ms': 'delay_ms',
        'message': 'message',
        'stop_when_failed': 'stop_when_failed',
        'continue_when_failed': 'continue_when_failed',
        'allowed_carrier': 'allowed_carrier',
        'prospectlist_id': 'prospectlist_id',
    },
    'required': ['name', 'sender_phone', 'delay_ms', 'message', 'status'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
@schema(schema=suggest_create_campaign_schemas)
def suggest_create_campaign(request, params):
    # print("params:",params)
    prospectlist_id = params.get('prospectlist_id') or None
    if not prospectlist_id:
        return JsonResponse({'error': 'prospectlist_id is required'}, status=status.HTTP_400_BAD_REQUEST)
    serializer = CreateCampaignSerializer(data=params)
    if not serializer.is_valid():
        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    campaign_data = serializer.validated_data
    # print("campaign_data:",campaign_data)
    # Lấy danh sách phone từ prospectlist_id
    try:
        prospectlist = ProspectList.objects.get(id=prospectlist_id)
        phone_numbers = prospectlist.get_phone_numbers()
        if not phone_numbers:
            return JsonResponse({'error': 'No phone numbers found in the prospect list'},
                                status=status.HTTP_400_BAD_REQUEST)
        campaign_data['phone_numbers'] = phone_numbers
    except ProspectList.DoesNotExist:
        return JsonResponse({'error': 'Prospect list not found'}, status=status.HTTP_404_NOT_FOUND)
    if campaign_data.get('scheduled_at'):
        campaign_data['status'] = 'pending'
    else:
        campaign_data['status'] = 'running'
    try:
        # Tạo campaign
        campaign = Campaign.objects.create(**campaign_data)

        # drop => change to worker
        # Handle sending
        # print('campaign_data in create:', campaign_data)
        # if not campaign_data.get('scheduled_at'):
        #     # Send immediately in background
        #     threading.Thread(target=CampaignService._send_campaign, args=(campaign.id,)).start()
        # else:
        #     # Schedule sending
        #     delay = (campaign.scheduled_at - timezone.now()).total_seconds()
        #     if delay > 0:
        #         threading.Timer(delay, CampaignService._send_campaign, args=(campaign.id,)).start()

        cur_campaign = Campaign.objects.filter(id=campaign.id).first()
        return JsonResponse({
            'message': 'Upload campaign with file',
            'data': {
                '_id': str(cur_campaign.id),
                'createdAt': cur_campaign.created_at.isoformat()
            }
        }, status=status.HTTP_201_CREATED)
    except ValidationError as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
