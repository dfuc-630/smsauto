# users/views.py
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .models import User, Role, USER_ROLE
from .serializers import (
    CreateUserSerializer, 
    UpdateUserSerializer, 
    UserSerializer, 
    UserDetailSerializer,
    RegisterUserSerializer
)
import uuid
from rest_framework.decorators import api_view, authentication_classes
from rest_framework.authentication import SessionAuthentication, TokenAuthentication
@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def create_user(request):
    """Create a new User"""
    if request.method == 'POST':
        name = request.data.get('name')
        email = request.data.get('email')
        password = request.data.get('password')
        age = request.data.get('age')
        role_id = request.data.get('role')
        
        # Validate required fields
        if not name or name.strip() == '':
            return JsonResponse({'error': 'Name không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not email or email.strip() == '':
            return JsonResponse({'error': 'Email không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not password or password.strip() == '':
            return JsonResponse({'error': 'Password không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not age:
            return JsonResponse({'error': 'Age không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not role_id:
            return JsonResponse({'error': 'Role không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            return JsonResponse({
                'error': f'The email {email} đã tồn tại trên hệ thống. Vui lòng sử dụng email khác'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate role ID
        try:
            uuid.UUID(role_id)
            role = Role.objects.get(id=role_id)
        except ValueError:
            return JsonResponse({'error': 'Role có định dạng là UUID'}, status=status.HTTP_400_BAD_REQUEST)
        except Role.DoesNotExist:
            return JsonResponse({'error': 'Role không tồn tại'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Create new user
            new_user = User.objects.create(
                name=name.strip(),
                email=email.strip(),
                password=password,  # Will be hashed in model's save method
                age=int(age),
                role=role,
                avatar=''
            )
            
            response_data = {
                'message': 'Create a new User',
                'data': {
                    '_id': str(new_user.id),
                    'createAt': new_user.created_at
                }
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def register_user(request):
    """Register a new user with USER role"""
    if request.method == 'POST':
        name = request.data.get('name')
        email = request.data.get('email')
        password = request.data.get('password')
        age = request.data.get('age')
        
        # Validate required fields
        if not name or name.strip() == '':
            return JsonResponse({'error': 'Name không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not email or email.strip() == '':
            return JsonResponse({'error': 'Email không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not password or password.strip() == '':
            return JsonResponse({'error': 'Password không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        if not age:
            return JsonResponse({'error': 'Age không được để trống'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if email already exists
        if User.objects.filter(email=email).exists():
            return JsonResponse({'error': 'Email đã tồn tại trên hệ thống'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Get USER role
            user_role = Role.objects.get(name=USER_ROLE)
        except Role.DoesNotExist:
            return JsonResponse({'error': 'User role không tồn tại trong hệ thống'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        try:
            # Create new user with USER role
            new_user = User.objects.create(
                name=name.strip(),
                email=email.strip(),
                password=password,  # Will be hashed in model's save method
                age=int(age),
                role=user_role
            )
            
            response_data = {
                'message': 'Register user successfully',
                'data': {
                    '_id': str(new_user.id),
                    'createAt': new_user.created_at
                }
            }
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def get_all_users(request):
    """Fetch user with paginate"""
    if request.method == 'GET':
        try:
            # Get pagination parameters
            current_page = int(request.GET.get('current', 1))
            page_size = int(request.GET.get('page_size', 10))
            
            # Get all users
            queryset = User.objects.select_related('role').all()
            
            # Apply search filters
            search = request.GET.get('search', '')
            if search:
                queryset = queryset.filter(
                    Q(name__icontains=search) |
                    Q(email__icontains=search)
                )
            
            # Apply role filter
            role_filter = request.GET.get('role', '')
            if role_filter:
                queryset = queryset.filter(role__name=role_filter)
            
            # Apply age range filters
            min_age = request.GET.get('minAge', '')
            max_age = request.GET.get('maxAge', '')
            if min_age:
                queryset = queryset.filter(age__gte=int(min_age))
            if max_age:
                queryset = queryset.filter(age__lte=int(max_age))
            
            # Order by created_at descending
            queryset = queryset.order_by('-created_at')
            
            # Count total items
            total_items = queryset.count()
            
            # Pagination
            paginator = Paginator(queryset, page_size)
            page_obj = paginator.get_page(current_page)
            
            # Serialize results (excluding password)
            serializer = UserSerializer(page_obj, many=True)
            
            response_data = {
                'message': 'Fetch user with paginate',
                'data': {
                    'meta': {
                        'current': current_page,
                        'page_size': page_size,
                        'pages': paginator.num_pages,
                        'total': total_items
                    },
                    'results': serializer.data
                }
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except ValueError as e:
            return JsonResponse({'error': 'Invalid pagination parameters'}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def get_user_by_id(request, user_id):
    """Fetch user by id"""
    if request.method == 'GET':
        try:
            # Validate UUID format
            uuid.UUID(user_id)
        except ValueError:
            return JsonResponse({'error': 'Not found user'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.select_related('role').get(id=user_id)
            serializer = UserDetailSerializer(user)
            
            response_data = {
                'message': 'Fetch user by id',
                'data': serializer.data
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return JsonResponse({'error': 'User does not exist.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['PATCH'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def update_user(request, user_id):
    """Update a User"""
    if request.method == 'PATCH':
        try:
            # Validate UUID format
            uuid.UUID(user_id)
        except ValueError:
            return JsonResponse({'error': f'Not found user with id = {user_id}'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(id=user_id)
            
            # Get update data
            name = request.data.get('name')
            email = request.data.get('email')
            password = request.data.get('password')
            age = request.data.get('age')
            role_id = request.data.get('role')
            
            # Validate role if provided
            if role_id:
                try:
                    uuid.UUID(role_id)
                    role = Role.objects.get(id=role_id)
                    user.role = role
                except ValueError:
                    return JsonResponse({'error': 'Role có định dạng là UUID'}, status=status.HTTP_400_BAD_REQUEST)
                except Role.DoesNotExist:
                    return JsonResponse({'error': 'Role không tồn tại'}, status=status.HTTP_400_BAD_REQUEST)
            
            # Update fields if provided
            if name is not None:
                user.name = name.strip()
            if email is not None:
                # Check if new email already exists (excluding current user)
                if User.objects.filter(email=email).exclude(id=user_id).exists():
                    return JsonResponse({'error': 'Email đã tồn tại trên hệ thống'}, status=status.HTTP_400_BAD_REQUEST)
                user.email = email.strip()
            if password is not None and password.strip() != '':
                user.password = password  # Will be hashed in model's save method
            if age is not None:
                user.age = int(age)
            
            user.save()
            
            response_data = {
                'message': 'Update a User',
                'data': {'updated': True}
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return JsonResponse({'error': f'Not found user with id = {user_id}'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@csrf_exempt
@api_view(['DELETE'])
@authentication_classes((SessionAuthentication, TokenAuthentication))
def delete_user(request, user_id):
    """Delete user by id"""
    if request.method == 'DELETE':
        try:
            # Validate UUID format
            uuid.UUID(user_id)
        except ValueError:
            return JsonResponse({'error': 'Not found user'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            user = User.objects.get(id=user_id)
            
            # Prevent deletion of admin account
            if user.email == 'admin@gmail.com':
                return JsonResponse({'error': 'Không thể xóa tài khoản admin'}, status=status.HTTP_400_BAD_REQUEST)
            
            user.delete()
            
            response_data = {
                'message': 'Delete user successfully',
                'data': {'deleted': True}
            }
            
            return Response(response_data, status=status.HTTP_200_OK)
            
        except User.DoesNotExist:
            return JsonResponse({'error': 'User does not exist.'}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

# Helper functions for authentication (similar to original service)

def find_user_by_email(email):
    """Find user by email with role populated"""
    try:
        return User.objects.select_related('role').get(email=email)
    except User.DoesNotExist:
        return None

def update_user_token(user_id, refresh_token):
    """Update user refresh token"""
    try:
        User.objects.filter(id=user_id).update(refresh_token=refresh_token)
        return True
    except:
        return False

def find_user_by_token(refresh_token):
    """Find user by refresh token"""
    try:
        return User.objects.select_related('role').get(refresh_token=refresh_token)
    except User.DoesNotExist:
        return None