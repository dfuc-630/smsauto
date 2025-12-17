# myapp/serializers.py
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.conf import settings
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from datetime import datetime, timedelta, timezone
from django.utils.translation import gettext_lazy as _


class EmailTokenObtainPairSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)

    def validate(self, attrs):
        email = attrs.get('email')

        user = self.get_user(email)
        if user is None:
            raise serializers.ValidationError(_('No active account found with the given credentials'))

        if not user.is_active:
            raise serializers.ValidationError(_('User account is disabled'))

        data = self.get_token(user)

        return data

    def get_user(self, email):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        if User.objects.filter(email=email).count() >= 2:
            raise serializers.ValidationError(_('Email is incorrect or duplicated.'))
        try:
            return User.objects.get(email=email)
        except User.DoesNotExist:
            return None

    def get_token(self, user):
        refresh = RefreshToken.for_user(user)
        access_token = refresh.access_token

        # Lấy thời gian hiện tại để tính thời gian hết hạn
        current_time = datetime.now(timezone.utc)
        access_token_expiry = current_time + settings.SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']
        refresh_token_expiry = current_time + settings.SIMPLE_JWT['REFRESH_TOKEN_LIFETIME']

        return {
            'refresh': str(refresh),
            'access': str(access_token),
            'access_token_expiry': access_token_expiry.isoformat(),
            'refresh_token_expiry': refresh_token_expiry.isoformat(),
        }
