from django.contrib.auth.models import User as Auth_User
from .serializers import EmailTokenObtainPairSerializer


def get_user_token_by_email(user_email):
    if Auth_User.objects.filter(email=user_email).count() != 1:
        return {'error': 'There is a problem with your email'}

    serializer = EmailTokenObtainPairSerializer(data={'email': user_email})
    serializer.is_valid(raise_exception=True)
    tokens = serializer.validated_data

    # Trả về thông tin của người dùng cùng với access token và refresh token
    data = {
        # 'user_id': auth_user.id,
        # 'username': auth_user.username,
        # 'email': auth_user.email,
        'token': tokens['access'],
        'refresh_token': tokens['refresh'],
    }
    return data
