"""
URL configuration for example project.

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
from django.urls import path, re_path, include
from django.conf import settings
from django.views.static import serve
from django.views.generic.base import RedirectView
from django.contrib.auth.models import AnonymousUser
from avtutils import views as utils_views
from avtutils.jwt.views import login as jwt_login
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from django.conf import settings
from django.conf.urls.static import static
from .admin_dev import LocalDevAdminSite, LocalDevModelAdmin

# Create custom admin site
admin_site = LocalDevAdminSite(name='admin')

# Re-register all models with LocalDevModelAdmin
from django.apps import apps
for model in apps.get_models():
    try:
        # Unregister from default admin first
        admin.site.unregister(model)
    except:
        pass
    
    # Register with custom admin
    try:
        admin_site.register(model, LocalDevModelAdmin)
    except:
        pass

urlpatterns = [
    path(r'', RedirectView.as_view(url='/admin/', permanent=False), name='index'),
    path(r'admin/login/', RedirectView.as_view(url='/admin/', permanent=False), name='index'),
    path('admin/', admin_site.urls),  # Use custom admin site
    # Disable OAuth login for local dev
    # path('login/', utils_views.get_authorization_code_web, name='login'),
    # path('oauth/login/', utils_views.get_authorization_code_web, name='oauth_login'),
    # path('oauth/callback/', utils_views.oauth_callback_web, name='oauth_callback'),
    # path('get_auth_code/', utils_views.get_authorization_code_api, name='get_authorization_code'),
    # path('api/v1/oauth/callback/', utils_views.oauth_callback_api, name='oauth_callback'),
    path('api/v1/auth/login', jwt_login),
    path('api/v1/user/login', jwt_login, name='user_login_obtain_auth_token'),
    path('api/v1/user/refresh_token', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/utils/', include('avtutils.urls')),
    path('api/v1/user/', include('user.urls')),

    
    
    path('api/v1/sms/', include('sms.urls')),
    path('api/v1/users/', include('users.urls')),
    path('api/v1/campaign/', include('campaign.urls')),
    path('api/v1/senders/', include('senders.urls')),
    path('api/v1/inbox/', include('inbox.urls')),
    path('api/v1/roles/', include('roles.urls')),
    path('api/v1/contact/', include('contact.urls')),
    path('api/v1/conversation/', include('conversation.urls')),
    path('api/v1/dashboard/', include('dashboard.urls')),
    path('api/v1/prospectlist/', include('prospectlist.urls')),

    # path('api/permissions/', include('permissions.urls')),

    # re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATIC_ROOT}),
]