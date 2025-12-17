from django.shortcuts import render, redirect
import os
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, HttpResponseNotFound, HttpResponseBadRequest
import requests
from avtutils.authentication import TokenAuthentication
from avtutils.permissions import IsAuthenticated
from . import models_utils
from django.contrib.auth import login, authenticate
from rest_framework.authtoken.models import Token
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import authenticate, logout
from dotenv import load_dotenv
load_dotenv()

# Create your views here.
@api_view(['GET'])
def get_authorization_code(request):
    client_id = os.environ.get('CLIENT_ID','')
    callback_url = os.environ.get('CALLBACK_USER_MANAGE_URL','')
    app_url = os.environ.get(f'USER_MANAGE_URL','')
    code_challenge = os.environ.get('CODE_CHALLENGE','')
    scope = 'read write'
    authorization_url = f"{app_url}/o/authorize/?response_type=code&code_challenge={code_challenge}&code_challenge_method=S256&client_id={client_id}&redirect_uri={callback_url}&scope={scope}"
    print(authorization_url)
    return redirect(authorization_url)

@api_view(['GET'])
def get_authorization_code2(request):
    client_id = os.environ.get('CLIENT_ID','')
    callback_url = os.environ.get('CALLBACK_USER_MANAGE_URL2','')
    app_url = os.environ.get(f'USER_MANAGE_URL','')
    code_challenge = os.environ.get('CODE_CHALLENGE','')
    scope = 'read write'
    authorization_url = f"{app_url}/o/authorize/?response_type=code&code_challenge={code_challenge}&code_challenge_method=S256&client_id={client_id}&redirect_uri={callback_url}&scope={scope}"
    print(authorization_url)
    return redirect(authorization_url)

@api_view(['GET'])
def oauth_callback(request):
    code = request.GET.get('code')
    print(code)
    if not code:
        return JsonResponse({"error": "No code provided"}, status=400)

    client_id = os.environ.get('CLIENT_ID','')
    client_secret = os.environ.get('CLIENT_SECRET','')
    CALLBACK_USER_MANAGE_URL = os.environ.get(f'CALLBACK_USER_MANAGE_URL','')
    redirect_uri = CALLBACK_USER_MANAGE_URL
    code_verifier = os.environ.get(f'CODE_VERIFIER','')
    app_url = os.environ.get(f'USER_MANAGE_URL','')
    token_url = f'{app_url}/o/token/'

    # Đổi authorization code lấy access token
    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': redirect_uri,
        'client_id': client_id,
        'client_secret': client_secret,
        'code_verifier': code_verifier
    }
    token_response = requests.post(token_url, data=token_data)
    token_response_data = token_response.json()
    print(token_response_data)
    access_token = token_response_data["access_token"]
    headers = {
        'Authorization': f'Bearer {access_token}'
    }

  

    # Gửi yêu cầu GET tới API với tiêu đề chứa token
    response = requests.get(f'{app_url}/api/v1/user/oauth/get_profile', headers=headers)
    print(response)
    # Kiểm tra mã trạng thái và in ra dữ liệu trả về
    if response.status_code == 200:
        data = response.json()
        user = models_utils.sync_user_profile(data)
        if user:
            token, created = Token.objects.get_or_create(user=user)
            context = {
                'token': token.key,
                'access_token': access_token
                # 'data': profile.to_dict()
            }
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
            return redirect('/')
        else:
            return JsonResponse(status=403, data={'error':'You must using an existed user. Please logout then login again!'})
    else:
        return JsonResponse(status=403, data={'error':'Invalid authentication'})
    
    
@api_view(['GET'])
def oauth_callback2(request):
    code = request.GET.get('code')
    print(code)
    if not code:
        return JsonResponse({"error": "No code provided"}, status=400)

    client_id = os.environ.get('CLIENT_ID','')
    client_secret = os.environ.get('CLIENT_SECRET','')
    CALLBACK_USER_MANAGE_URL = os.environ.get(f'CALLBACK_USER_MANAGE_URL2','')
    redirect_uri = CALLBACK_USER_MANAGE_URL
    code_verifier = os.environ.get(f'CODE_VERIFIER','')
    app_url = os.environ.get(f'USER_MANAGE_URL','')
    token_url = f'{app_url}/o/token/'

    # Đổi authorization code lấy access token
    token_data = {
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': redirect_uri,
        'client_id': client_id,
        'client_secret': client_secret,
        'code_verifier': code_verifier
    }
    token_response = requests.post(token_url, data=token_data)
    token_response_data = token_response.json()
    print(token_response_data)
    access_token = token_response_data["access_token"]
    headers = {
        'Authorization': f'Bearer {access_token}'
    }

    # Gửi yêu cầu GET tới API với tiêu đề chứa token
    response = requests.get(f'{app_url}/api/v1/user/oauth/get_profile', headers=headers)
    print(response)
    # Kiểm tra mã trạng thái và in ra dữ liệu trả về
    if response.status_code == 200:
        data = response.json()
        user = models_utils.sync_user_profile(data)
        if user:
            token, created = Token.objects.get_or_create(user=user)
            context = {
                'token': token.key,
                'access_token': access_token
                # 'data': profile.to_dict()
            }
            user.backend = 'django.contrib.auth.backends.ModelBackend'
            login(request, user)
            return JsonResponse(data=context)
        else:
            return JsonResponse(status=403, data={'error':'You must using an existed user. Please logout then login again!'})
    else:
        return JsonResponse(status=403, data={'error':'Invalid authentication'})
    
# @csrf_exempt
@api_view(['GET', 'POST'])
# @authentication_classes((TokenAuthentication,))
# @permission_classes([IsAuthenticated])
# @schema(schema=get_accesstoken_schemas)
def authenticate_with_google(request, token):
    if request.method == 'GET':
        access_token = token
        if access_token:
            try:
                headers = {'Authorization': f'Bearer {access_token}'}
                google_response = requests.get('https://www.googleapis.com/oauth2/v3/userinfo', headers=headers)
                google_data = google_response.json()
                email = google_data.get('email')
                if email is not None:
                    first_name = google_data.get('given_name') or email
                    last_name = google_data.get('family_name') or ''
                    data = {
                        'email':email,
                        'username': email,
                        'first_name': first_name,
                        'last_name': last_name
                    }
                    user = models_utils.sync_user_profile(data)
                    if user:
                        token, created = Token.objects.get_or_create(user=user)
                        user.backend = 'django.contrib.auth.backends.ModelBackend'
                        login(request, user)
                        return redirect('/')
                    return JsonResponse(status=403, data={'error':'You must using an existed user. Please logout then login again!'})
                else:
                    return JsonResponse(status=403, data={'error':'profile cannot generated'})
            except requests.exceptions.RequestException as e:
                return JsonResponse({'error': f'Request to Google API failed. {str(e)}'}, status=403)
        else:
            return JsonResponse({'error': 'Access token is missing'}, status=403)
    else:
        return JsonResponse({'error': 'Invalid request method'}, status=403)
    
@csrf_exempt
@api_view(['GET', 'POST'])
@authentication_classes((TokenAuthentication,))
# @permission_classes((IsAuthenticated,))
# @schema(schema=user_logout_schemas)
def user_logout(request):
    if request.user and request.user.is_authenticated:
        logout(request)
    return HttpResponseRedirect('/login/')