import os

from django.views.decorators.csrf import csrf_exempt
from django.conf import settings
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.utils import timezone
from django.shortcuts import redirect, render
from django.contrib.auth import login
from django.contrib.auth.models import User as Auth_User

from rest_framework.decorators import api_view, authentication_classes, permission_classes
import requests
import logging
from . import utils, models, models_utils
from .schema import schema, empty_schemas
from .authentication import SessionAuthentication, TokenAuthentication
from .permissions import IsAuthenticated
from .hash import h4
from .decorators import avt_permission_required
from rest_framework import status
from avtutils.jwt.model_utils import get_user_token_by_email

logger = logging.getLogger(__name__)

# Create your views here.
upload_file_schemas = {
    'properties': {},
    'required': [], 'bool_args': [], 'int_args': [], 'float_args': [],
}


@csrf_exempt
@api_view(['POST'])
@authentication_classes((SessionAuthentication, TokenAuthentication,))
@permission_classes((IsAuthenticated,))
# @avt_permission_required(perm=['avtutils.upload_file.create'])
@schema(schema=upload_file_schemas)
def upload_file(request, params, module):
    """
    Get office IPs
    :param request:
    :param params:
    :param module:
    :return:
    """
    if request.method == 'POST':
        module_name = 'files'  # stop allow multi modules - force to use 1 module
        if not request.user.is_authenticated:
            return JsonResponse(status=403, data={'error': 1403, 'message': 'Forbidden'})
        owner = request.user if request.user.is_authenticated else None

        up_file = request.FILES['file']
        org_file_name = ''.join([c for c in up_file.name if c.isalpha() or c.isdigit() or c == '.'])
        # add random string to ignore duplicate
        file_base, file_extension = org_file_name.rsplit('.', 1)
        file_name = f"{utils.get_random_string(16)}_{h4(timezone.now().strftime('%Y%m%d%H%M%S'))}.{file_extension}"
        file_dir = os.path.join(settings.MEDIA_ROOT, module_name)
        os.makedirs(file_dir, exist_ok=True)
        file_path = os.path.join(settings.MEDIA_ROOT, module_name, file_name)
        destination = open(file_path, 'wb+')
        for chunk in up_file.chunks():
            destination.write(chunk)
        destination.close()
        with open(file_path, 'rb') as fi:
            md5_hash = models_utils.hash_file(fi)
        uploaded_file = models.UploadFile.objects.filter(hash=md5_hash).first()
        if not uploaded_file:
            uploaded_file = models.UploadFile.objects.create(
                hash=md5_hash, name=org_file_name[:100], owner=owner, file=F'{module_name}/{file_name}')

        return JsonResponse(status=200, data={'error': 0, module: f'{uploaded_file.file}'})
    else:
        return JsonResponse(status=400, data={'error': 'Bad request'})


@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication,))
@permission_classes((IsAuthenticated,))
@schema(schema=empty_schemas)
def refresh_token(request, params):
    # token = Token.objects.filter(user=request.user).first()
    # return JsonResponse(data={'token': token.key})
    # token = Token.objects.filter(user=request.user).first()
    return JsonResponse(data={'token': request.auth.pk})


authenticate_scope = 'read write'
client_id = os.environ.get('USER_MANAGER_CLIENT_ID', '')
client_secret = os.environ.get('USER_MANAGER_CLIENT_SECRET', '')
user_manager_app_url = os.environ.get(f'USER_MANAGER_URL', '')
code_challenge = os.environ.get('USER_MANAGER_CODE_CHALLENGE', '')
code_verifier = os.environ.get(f'USER_MANAGER_CODE_VERIFIER', '')
home_url = os.environ.get(f'APP_HOME_URL', '/')
app_url = os.environ.get(f'APP_HOST', '127.0.0.1:8000')
user_manager_callback_url = f'{"http" if ":" in app_url else "https"}://{app_url}/oauth/callback/'


def get_callback_url(request, callback_path='/oauth/callback/'):
    try:
        callback_url = request.build_absolute_uri(callback_path)
    except Exception as ex:
        logger.exception(ex)
        callback_url = user_manager_callback_url
    return callback_url


def get_authorization_code(request, callback_path='/oauth/callback/'):
    callback_url = get_callback_url(request, callback_path)
    authorization_url = f"{user_manager_app_url}/o/authorize/?response_type=code&code_challenge={code_challenge}&code_challenge_method=S256&client_id={client_id}&redirect_uri={callback_url}&scope={authenticate_scope}"
    return authorization_url


@api_view(['GET'])
def get_authorization_code_api(request):
    authorization_url = get_authorization_code(request, '/callback/')
    return JsonResponse({"detail": "Authorization URL opened in browser", "data": authorization_url})


@api_view(['GET'])
def get_authorization_code_web(request):
    authorization_url = get_authorization_code(request, '/oauth/callback/')
    return redirect(authorization_url)


def oauth_callback_do_login(request, callback_path='/oauth/callback/'):
    try:
        code = request.GET.get('code')
        callback_url = get_callback_url(request, callback_path)
        if not code:
            return JsonResponse({"error": "No code provided"}, status=400)
        # Đổi authorization code lấy access token
        token_data = {
            'grant_type': 'authorization_code',
            'code': code,
            'redirect_uri': callback_url,
            'client_id': client_id,
            'client_secret': client_secret,
            'code_verifier': code_verifier
        }
        token_response = requests.post(f'{user_manager_app_url}/o/token/', data=token_data)
        token_response_data = token_response.json()
        # access_token = token_response_data["access_token"]
        headers = {'Authorization': f'Bearer {token_response_data["access_token"]}'}

        response = requests.get(f'{user_manager_app_url}/api/v1/user/oauth/get_profile', headers=headers)
        if not response.ok:
            raise Exception('Invalid authentication')
            # return JsonResponse(status=403, data={'error': 'Invalid authentication'})
        data = response.json()
        user = models_utils.sync_user_profile(data)
        return user
    except Exception as ex:
        logger.exception(ex)
        return None


@api_view(['GET'])
def oauth_callback_api(request):
    try:
        user = oauth_callback_do_login(request, '/callback/')
        if not user:
            return JsonResponse(status=403, data={'error': 'profile cannot generated'})

        user_email = user.email
        # Tạo serializer để tạo JWT token
        response_data = get_user_token_by_email(user_email=user_email)
        if response_data.get('error'):
            return JsonResponse({'error': response_data.get('error')}, status=status.HTTP_403_FORBIDDEN)

        return JsonResponse(response_data, status=status.HTTP_200_OK)
        # return JsonResponse({'token': token.key})

    except Exception as ex:
        logger.exception(ex)
        return JsonResponse(status=403, data={'error': f'Invalid authentication {ex}'})


@api_view(['GET'])
def oauth_callback_web(request):
    try:
        user = oauth_callback_do_login(request, '/oauth/callback/')
        if user:
            # django app self-login
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
        else:
            return redirect('/404.html')
    except Exception as ex:
        logger.exception(ex)
        return redirect('/404.html')

    return redirect(home_url)


get_upload_file_schemas = {
    'properties': {'name': 'name', 'owner__email': 'owner__email', 'hash': 'hash'},
    'required': ['name'],
    'bool_args': [],  # convert value to bool
    'int_args': [],  # convert value to int
    'float_args': [],  # convert value to float
}


@csrf_exempt
@api_view(['GET'])
@authentication_classes((SessionAuthentication, TokenAuthentication,))
@avt_permission_required(perm=['avtutils.view_upload_file'])
@schema(schema=get_upload_file_schemas)
def get_upload_files(request, params):
    '''
    :param request:
    :param params:
    :return:
    '''
    params['owner'] = request.user
    ret = utils.get_data_in_page_and_fields(models.UploadFile.objects.filter(), 'files', params, request.GET)
    # ret = utils.get_data_in_page_and_fields(models.UploadFile, 'credit_history', params, request.GET) => also okie
    return JsonResponse(ret)
