"""
URL configuration for avtbaw project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path,include
from django.urls import re_path
from rest_framework.authtoken import views as authtoken_views
from . import views
from . import avt_views

urlpatterns = [
    path('get_auth_code/', views.get_authorization_code, name='get_authorization_code'),
    path('get_auth_code2/', views.get_authorization_code2, name='get_authorization_code'),
    path('oauth/callback/', views.oauth_callback, name='oauth_callback'),
    path('oauth/callback2/', views.oauth_callback2, name='oauth_callback'),
    path('google_token/<str:token>', views.authenticate_with_google, name='authenticate_with_google'),
    path('login', authtoken_views.obtain_auth_token, name='user_login_obtain_auth_token'),
    path('logout', views.user_logout, name='user_logout'),
    
    # avt_views.py
    path('get_user_details', avt_views.get_user_details, name='get_user_details'),
]
