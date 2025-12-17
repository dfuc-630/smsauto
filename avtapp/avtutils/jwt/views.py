from django.contrib.auth.models import User as Auth_User
from rest_framework.decorators import api_view, authentication_classes, permission_classes
import logging
from avtutils.schema import schema
from rest_framework.response import Response
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, HttpResponseNotFound, HttpResponseBadRequest
from rest_framework import status
from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.utils import timezone

# from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
# from .serializers import EmailTokenObtainPairSerializers
from .model_utils import get_user_token_by_email
from ..models import UserConfig

# Auth_User._meta.get_field('email')._unique = True

get_user_schemas = {
    'properties': {'id': 'id', 'user_id': 'base_user__id', 'username': 'username', 'email': 'email',
                   'password': 'password', 'is_active': 'is_active',
                   'first_name': 'first_name', 'last_name': 'last_name'},
    'required': [],
    'bool_args': [],
    'int_args': [],
    'float_args': [],
}


@csrf_exempt
@api_view(['POST'])
@schema(schema=get_user_schemas)
def login(request, params):
    if request.method == 'POST':
        email = params.get('username')
        password = params.get('password')
        if not email or not password:
            return JsonResponse({'error': 'Email and password are required.'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            # Kiểm tra xem người dùng đã tồn tại và mật khẩu hợp lệ
            auth_user = Auth_User.objects.get(username=email)

            if not auth_user.is_active or not auth_user.check_password(password):
                return JsonResponse({'error': 'User account is not active or password is incorrect.'},
                                    status=status.HTTP_403_FORBIDDEN)

            user_email = auth_user.email
            # if Auth_User.objects.filter(email=user_email).count() >= 2:
            #     return Response({'error': 'Email is incorrect or duplicated.'}, status=status.HTTP_403_FORBIDDEN)

            # Tạo serializer để tạo JWT token
            response_data = get_user_token_by_email(user_email=user_email)
            if response_data.get('error'):
                return JsonResponse({'error': response_data.get('error')}, status=status.HTTP_403_FORBIDDEN)

            user_config, created = UserConfig.objects.get_or_create(user=auth_user)
            user_config.last_login = timezone.now()
            user_config.save()

            return Response(response_data, status=status.HTTP_200_OK)
        except Auth_User.DoesNotExist:
            return JsonResponse({'error': 'User does not exist.'}, status=status.HTTP_400_BAD_REQUEST)
