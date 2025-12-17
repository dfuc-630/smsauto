from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from django.contrib.auth.models import User
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from rest_framework import status
from .models import Role, Permission
from .serializers import CreateRoleSerializer, UpdateRoleSerializer, RoleSerializer, RoleDetailSerializer

from django.views.decorators.csrf import csrf_exempt
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
from avtapp.schema import schema
from avtutils.decorators import avt_permission_required

# Schema definitions
create_role_schemas = {
    'properties': {
        'name': 'name',
        'description': 'description',
        'permissions': 'permissions',
    },
    'required': ['name', 'description', 'permissions'],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@schema(schema=create_role_schemas)
# @avt_permission_required(perm=['roles.create_role'])
def create_role(request, params):
    """Create a new role"""
    name = params.get('name')
    
    # Check if role with same name already exists
    if Role.objects.filter(name=name).exists():
        return JsonResponse({'error': f'Role với name={name} đã tồn tại'}, status=status.HTTP_400_BAD_REQUEST)
    
    serializer = CreateRoleSerializer(data=params)
    if serializer.is_valid():
        try:
            new_role = serializer.save()
            return JsonResponse({
                'message': 'Create a new role',
                'data': {
                    '_id': new_role.id,
                    'created_at': new_role.created_at
                }
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
    return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)

get_role_list_schemas = {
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
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@schema(schema=get_role_list_schemas)
# @avt_permission_required(perm=['roles.get_role_list'])
def get_role_list(request, params):
    """Fetch role with pagination"""
    current = params.get('current', 1)
    page_size = params.get('page_size', 10)
    search = params.get('search', '')
    
    queryset = Role.objects.all().order_by('-created_at')
    
    # Apply search filter if provided
    if search:
        queryset = queryset.filter(
            name__icontains=search
        ) | queryset.filter(
            description__icontains=search
        )
    
    # Pagination
    paginator = Paginator(queryset, page_size)
    page_obj = paginator.get_page(current)
    
    serializer = RoleSerializer(page_obj.object_list, many=True)
    
    return JsonResponse({
        'message': 'Fetch role with pagination',
        'meta': {
            'current': current,
            'page_size': page_size,
            'pages': paginator.num_pages,
            'total': paginator.count,
        },
        'results': serializer.data
    })

get_role_detail_schemas = {
    'properties': {
        'id': 'id',
    },
    'required': ['id'],
    'bool_args': [],
    'int_args': ['id'],
    'float_args': [],
}
@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@schema(schema=get_role_detail_schemas)
# @avt_permission_required(perm=['roles.get_role_detail'])
def get_role_detail(request, params, role_id):
    """Fetch role by id"""
    # role_id = params.get('id')
    
    # if not role_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        role = Role.objects.prefetch_related('permissions').get(id=role_id)
        serializer = RoleDetailSerializer(role)
        return JsonResponse({
            'message': 'Fetch role by id',
            'data': serializer.data
        })
    except Role.DoesNotExist:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_400_BAD_REQUEST)

update_role_schemas = {
    'properties': {
        'name': 'name',
        'description': 'description',
        'permissions': 'permissions',
    },
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}
@csrf_exempt
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
@schema(schema=update_role_schemas)
# @avt_permission_required(perm=['roles.update_role'])
def update_role(request, params, role_id):
    """Update a role"""
    # role_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    # if not role_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        role = Role.objects.get(id=role_id)
        serializer = UpdateRoleSerializer(role, data=params, partial=True)
        
        if serializer.is_valid():
            updated_role = serializer.save()
            return JsonResponse({
                'message': 'Update a role',
                'data': RoleSerializer(updated_role).data
            })
        return JsonResponse({'error': serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
        
    except Role.DoesNotExist:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_400_BAD_REQUEST)

delete_role_schemas = {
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
# @schema(schema=delete_role_schemas)
# @avt_permission_required(perm=['roles.delete_role'])
def delete_role(request, role_id):
    """Delete a role"""
    # role_id = request.resolver_match.kwargs.get('id')  # From URL parameter
    
    # if not role_id:
    #     return JsonResponse({'error': 'ID is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        role = Role.objects.get(id=role_id)
        
        # Check if role is ADMIN
        if role.name == 'ADMIN':
            return JsonResponse({'error': 'Không thể xóa role admin'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if role is being used by users
        # Giả sử có model User với foreign key to Role
        try:
            from django.contrib.auth.models import User
            # Nếu có custom User model với role field:
            # users_with_role = User.objects.filter(role=role)
            # if users_with_role.exists():
            #     return JsonResponse({'error': 'Role đang được sử dụng không thể xóa'}, status=status.HTTP_400_BAD_REQUEST)
        except:
            pass
        
        role.delete()
        return JsonResponse({
            'message': 'Delete a role',
            'data': {'deleted': True}
        })
        
    except Role.DoesNotExist:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_404_NOT_FOUND)
    except ValueError:
        return JsonResponse({'error': 'Not found role'}, status=status.HTTP_400_BAD_REQUEST)