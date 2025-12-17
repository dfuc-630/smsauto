from django.http import JsonResponse
from django.core.paginator import Paginator
from rest_framework import status
from .models import Sender
from .serializers import CreateSenderSerializer, UpdateSenderSerializer, SenderSerializer

from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required
from avtutils.permissions import IsAuthenticated
from avtutils.authentication import SessionAuthentication, TokenAuthentication
# Schema definitions
create_sender_schemas = {
    'properties': {
        'name': 'name',
        'phone_number': 'phone_number',
        'ip_address': 'ip_address',
        'password': 'password',
        'description': 'description',
        'is_active': 'is_active',
    },
    'required': ['name', 'phone_number', 'ip_address', 'password', 'description', 'is_active'],
    'bool_args': ['is_active'],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=create_sender_schemas)
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['senders.create_sender'])
def create_sender(request, params):
    """Create a new sender"""
    serializer = CreateSenderSerializer(data=params)
    if serializer.is_valid():
        try:
            new_sender = serializer.save()
            return JsonResponse({
                'message': 'Create a new sender',
                'data': {
                    '_id': new_sender.id,
                    'created_at': new_sender.created_at
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

get_sender_list_schemas = {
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
@schema(schema=get_sender_list_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['senders.get_sender_list'])
def get_sender_list(request, params):
    """Fetch sender with pagination"""
    current = params.get('current', 1)
    page_size = params.get('page_size', 10)
    search = params.get('search', '')
    
    queryset = Sender.objects.all().order_by('-created_at')
    
    # Apply search filter if provided
    if search:
        queryset = queryset.filter(
            name__icontains=search
        ) | queryset.filter(
            phone_number__icontains=search
        ) | queryset.filter(
            ip_address__icontains=search
        ) | queryset.filter(
            description__icontains=search
        )
    
    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(current)
    
    serializer = SenderSerializer(page_obj.object_list, many=True)
    
    return JsonResponse({
        'message': 'Fetch sender with pagination',
        'meta': {
            'current': current,
            'page_size': page_size,
            'pages': paginator.num_pages,
            'total': paginator.count,
        },
        'results': serializer.data
    })

get_sender_detail_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': ['id'],
    'float_args': [],
}
@csrf_exempt
@schema(schema=get_sender_detail_schemas)
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['senders.get_sender_detail'])
def get_sender_detail(request, params, sender_id):
    """Fetch a sender by id"""
    # sender_id = params.get('id')
    
    # if not sender_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        sender = Sender.objects.get(id=sender_id)
        serializer = SenderSerializer(sender)
        return JsonResponse({
            'message': 'Fetch a sender by id',
            'data': serializer.data
        })
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Not found sender'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Not found sender'}, status=status.HTTP_400_BAD_REQUEST)

update_sender_schemas = {
    'properties': {
        'name': 'name',
        'phone_number': 'phone_number',
        'ip_address': 'ip_address',
        'password': 'password',
        'description': 'description',
        'is_active': 'is_active',
        'allow_internal': 'allow_internal',
        'allow_external': 'allow_external',
        'auto_renew': 'auto_renew',
        'switchboard': 'switchboard',
        'switchboard_message': 'switchboard_message',
        'promotion_package': 'promotion_package',
        'promotion_duration': 'promotion_duration',
        'promotion_date': 'promotion_date',
        'promotion_time': 'promotion_time',
        'promotion_internal_sms': 'promotion_internal_sms',
        'promotion_external_sms': 'promotion_external_sms',
        'promotion_add_internal_sms': 'promotion_add_internal_sms',
        'promotion_add_external_sms': 'promotion_add_external_sms',
    },
    'required': [],
    'bool_args': ['is_active'],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@schema(schema=update_sender_schemas)
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @avt_permission_required(perm=['senders.update_sender'])
def update_sender(request, params, sender_id):
    """Update a senders by id"""
    # sender_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    # if not sender_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    if not params.get("promotion_date") or str(params.get("promotion_date")).lower() in ["null", "none", ""]:
        params["promotion_date"] = None

    if params.get("promotion_time") in ["", "null"]:
        params["promotion_time"] = None
    print("promotion_date raw:", params.get("promotion_date"), type(params.get("promotion_date")))
    try:
        sender = Sender.objects.get(id=sender_id)
        serializer = UpdateSenderSerializer(sender, data=params, partial=True)
        
        if serializer.is_valid():
            updated_sender = serializer.save()
            return JsonResponse({
                'message': 'Update a senders by id',
                'data': SenderSerializer(updated_sender).data
            })
        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Sender not found'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)

delete_sender_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': ['id'],
    'float_args': [],
}
@csrf_exempt
@api_view(['DELETE', 'POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@permission_classes([IsAuthenticated])
# @schema(schema=delete_sender_schemas)
# @avt_permission_required(perm=['senders.delete_sender'])
def delete_sender(request, sender_id):
    """Delete a senders by id"""
    try:
        sender = Sender.objects.get(id=sender_id)
        sender.delete()
        return JsonResponse({
            'message': 'Delete a senders by id',
            'data': {'deleted': True}
        })
    except Sender.DoesNotExist:
        return JsonResponse({'error': 'Sender not found'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Invalid ID format'}, status=status.HTTP_400_BAD_REQUEST)
