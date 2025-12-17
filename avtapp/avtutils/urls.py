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
from django.urls import path
from . import views
from avtutils.jwt.views import login as jwt_login
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path('upload_file/<slug:module>', views.upload_file, name='utils_upload_file'),
    path('refresh_token', TokenRefreshView.as_view(), name='utils_refresh_token'),
    path('get_upload_files', views.get_upload_files, name='utils_get_upload_files')

    # re_path(r'^imageUpload', views.FileUploadView.as_view()),
]
