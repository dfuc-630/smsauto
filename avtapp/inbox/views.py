import requests
from django.http import JsonResponse
import os
from django.conf import settings
from django.core.paginator import Paginator
from django.db import transaction
from rest_framework import status
from .models import Inbox
from senders.models import Sender
from .serializers import CreateInboxSerializer, UpdateInboxSerializer, InboxSerializer, FetchFromPythonSerializer
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required
from dotenv import load_dotenv
load_dotenv()
from django.utils import timezone
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication
create_inbox_schemas = {
    'properties': {
        'phone': 'phone',
        'content': 'content',
        'received_at': 'received_at',
        'received_phone': 'received_phone',
    },
    'required': ['phone', 'content', 'received_at', 'received_phone'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=create_inbox_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['inbox.create_inbox'])
def create_inbox(request, params):
    """Create a new inbox"""
    serializer = CreateInboxSerializer(data=params)
    if serializer.is_valid():
        try:
            new_inbox = serializer.save()
            return JsonResponse({
                'message': 'Create a new inbox',
                'data': {
                    '_id': new_inbox.id,
                    'created_at': new_inbox.created_at
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

fetch_from_python_schemas = {
    'properties': {
        'received_phone': 'received_phone',
    },
    'required': ['received_phone'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=fetch_from_python_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['inbox.fetch_from_python'])
def fetch_from_python(request, params):
    """Fetch messages from Python API and save to database"""
    received_phone = params.get('received_phone')
    
    if not received_phone:
        return JsonResponse({'error': 'received_phone is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Find sender by phone number
        sender = Sender.objects.filter(phone_number=received_phone).first()
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Không tìm thấy receivedPhone phù hợp'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        # Call Python SMS API
        response = sender.read_sms(received_phone)
        print("check4")
        return response
    except requests.RequestException as e:
        return JsonResponse({'error': f'API call failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

count_sms_schemas = {
    'properties': {
        'received_phone': 'received_phone',
    },
    'required': ['received_phone'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}

@csrf_exempt
@schema(schema=count_sms_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def count_sms_from_python(request, params):
    """Gọi API Python để lấy số lượng SMS trong modem"""
    received_phone = params.get('received_phone')
    if not received_phone:
        return JsonResponse({'error': 'received_phone is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        sender = Sender.objects.filter(phone_number=received_phone).first()
        print("sender:", sender)
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Không tìm thấy receivedPhone phù hợp'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        sms_api_url = sender.SMS_API_URL
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")

        response = requests.post(
            f"{sms_api_url}/sms-count/",
            data={'ip_address': sender.ip_address}
        )
        resp_json = response.json()
        return JsonResponse(resp_json, status=response.status_code)
    except requests.RequestException as e:
        return JsonResponse({'error': f'API call failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



delete_last_sms_schemas = {
    'properties': {
        'received_phone': 'received_phone',
        'count': 'count'
    },
    'required': ['received_phone'],
    'bool_args': [],
    'int_args': ['count'],
    'float_args': [],
}

@csrf_exempt
@schema(schema=delete_last_sms_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
def delete_last_sms_from_python(request, params):
    """Gọi API Python để xóa tin nhắn cuối cùng trong modem"""
    received_phone = params.get('received_phone')
    count = params.get('count', 1)

    if not received_phone:
        return JsonResponse({'error': 'received_phone is required'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        sender = Sender.objects.filter(phone_number=received_phone).first()
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Không tìm thấy receivedPhone phù hợp'}, status=status.HTTP_400_BAD_REQUEST)

    try:
        sms_api_url = sender.SMS_API_URL
        if "0.0.0.0" in sms_api_url:
            sms_api_url = sms_api_url.replace("0.0.0.0", "127.0.0.1")

        response = requests.post(
            f"{sms_api_url}/delete-last-sms/",
            data={'ip_address': sender.ip_address, 'count': count}
        )
        resp_json = response.json()
        return JsonResponse(resp_json, status=response.status_code)
    except requests.RequestException as e:
        return JsonResponse({'error': f'API call failed: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



get_inbox_list_schemas = {
    'properties': {
        'current': 'current',
        'page_size': 'page_size',
        'search': 'search',
    },
    'required': [],
    'bool_args': [],
    'int_args': ['current', 'page_size'],
    'float_args': [],
}
@csrf_exempt
@schema(schema=get_inbox_list_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['inbox.get_inbox_list'])
def get_inbox_list(request, params):
    """Fetch Inbox with pagination"""
    current = params.get('current', 1)
    page_size = params.get('page_size', 10)
    search = params.get('search', '')
    
    queryset = Inbox.objects.all().order_by('-received_at', '-created_at')
    
    # Apply search filter if provided
    if search:
        queryset = queryset.filter(
            phone__icontains=search
        ) | queryset.filter(
            content__icontains=search
        ) | queryset.filter(
            received_phone__icontains=search
        )
    
    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(current)
    
    serializer = InboxSerializer(page_obj.object_list, many=True)
    
    return JsonResponse({
        'message': 'Fetch Inbox with pagination',
        'meta': {
            'current': current,
            'page_size': page_size,
            'pages': paginator.num_pages,
            'total': paginator.count,
        },
        'results': serializer.data
    })

get_inbox_detail_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': ['id'],
    'float_args': [],
}
@csrf_exempt
@schema(schema=get_inbox_detail_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['inbox.get_inbox_detail'])
def get_inbox_detail(request, params, inbox_id):
    """Fetch a inbox by id"""
    # inbox_id = params.get('id')
    
    # if not inbox_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        inbox = Inbox.objects.get(id=inbox_id)
        serializer = InboxSerializer(inbox)
        return JsonResponse({
            'message': 'Fetch a inbox by id',
            'data': serializer.data
        })
    except Inbox.DoesNotExist:
        return JsonResponse({'error': 'Inbox not found'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)

update_inbox_schemas = {
    'properties': {
        'phone': 'phone',
        'content': 'content',
        'received_at': 'received_at',
        'received_phone': 'received_phone',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=update_inbox_schemas)
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['inbox.update_inbox'])
def update_inbox(request, params, inbox_id):
    """Update inbox by id"""
    # inbox_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    # if not inbox_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        inbox = Inbox.objects.get(id=inbox_id)
        serializer = UpdateInboxSerializer(inbox, data=params, partial=True)
        
        if serializer.is_valid():
            updated_inbox = serializer.save()
            return JsonResponse({
                'message': 'Inbox updated successfully',
                'data': InboxSerializer(updated_inbox).data
            })
        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        
    except Inbox.DoesNotExist:
        return JsonResponse({'error': 'Inbox not found'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)

delete_inbox_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': ['id'],
    'float_args': [],
}
@csrf_exempt
@api_view(['DELETE'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @schema(schema=delete_inbox_schemas)
# @avt_permission_required(perm=['inbox.delete_inbox'])
def delete_inbox(request, inbox_id):
    """Delete a Inbox by id"""
    # inbox_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    # if not inbox_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        inbox = Inbox.objects.get(id=inbox_id)
        inbox.delete()
        return JsonResponse({
            'message': 'Delete a Inbox by id',
            'data': {'deleted': True}
        })
    except Inbox.DoesNotExist:
        return JsonResponse({'error': 'Inbox not found'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)

