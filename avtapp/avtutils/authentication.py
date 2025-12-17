"""
Provides various authentication policies.
"""
import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _

from rest_framework import HTTP_HEADER_ENCODING, exceptions
from rest_framework.authentication import SessionAuthentication as RestFrameworkSessionAuthentication
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from .constant import application_group_name
import logging

logger = logging.getLogger(__name__)


class SessionAuthentication(RestFrameworkSessionAuthentication):
    def authenticate(self, request):
        """
        return None
        :param request:
        :return:
        """
        return None

    def enforce_csrf(self, request):
        """
        Enforce CSRF validation for session based authentication.
        """

        def dummy_get_response(request):  # pragma: no cover
            return None

        # check = CSRFCheck(dummy_get_response)
        # populates request.META['CSRF_COOKIE'], which is used in process_view()
        # check.process_request(request)
        # reason = check.process_view(request, None, (), {})
        # if reason:
        #     # CSRF failed, bail with explicit error message
        #     raise exceptions.PermissionDenied('CSRF Failed: %s' % reason)
        pass


class TokenAuthentication(BaseAuthentication):
    """
    JWT based authentication.


    Clients should authenticate by passing the token key in the "Authorization"
    HTTP header, prepended with the string "Bearer ".  For example:


        Authorization: Bearer <your_jwt_token>
    """

    keyword = 'Bearer'

    def authenticate(self, request):
        auth = get_authorization_header(request).split()

        if not auth or auth[0].lower() != self.keyword.lower().encode():
            return None

        if len(auth) == 1:
            msg = _('Invalid token header. No credentials provided.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)
        elif len(auth) > 2:
            msg = _('Invalid token header. Token string should not contain spaces.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)

        try:
            token = auth[1].decode()
        except UnicodeError:
            msg = _('Invalid token header. Token string should not contain invalid characters.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)

        return self.authenticate_credentials(token)

    def authenticate_credentials(self, token):
        try:
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed(_('Token has expired'))
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed(_('Invalid token'))

        user_model = get_user_model()
        try:
            user = user_model.objects.get(email=payload['email'])
        except user_model.DoesNotExist:
            raise exceptions.AuthenticationFailed(_('User not found'))

        if not user.is_active:
            raise exceptions.AuthenticationFailed(_('User is inactive'))

        return (user, token)

    def authenticate_header(self, request):
        return self.keyword


class SimpleTokenAuthentication(BaseAuthentication):
    """
    Simple token based authentication.

    Clients should authenticate by passing the token key in the "Authorization"
    HTTP header, prepended with the string "Token ".  For example:

        Authorization: Token 401f7ac837da42b97f613d789819ff93537bee6a
    """

    keyword = 'Bearer'
    model = None

    def get_model(self):
        if self.model is not None:
            return self.model
        from rest_framework.authtoken.models import Token
        return Token

    """
    A custom token model may be used, but must have the following properties.

    * key -- The string identifying the token
    * user -- The user to which the token belongs
    """

    def authenticate(self, request):
        auth = get_authorization_header(request).split()

        if not auth or auth[0].lower() != self.keyword.lower().encode():
            return None

        if len(auth) == 1:
            msg = _('Invalid token header. No credentials provided.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)
        elif len(auth) > 2:
            msg = _('Invalid token header. Token string should not contain spaces.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)

        try:
            token = auth[1].decode()
        except UnicodeError:
            msg = _('Invalid token header. Token string should not contain invalid characters.')
            logger.info(msg)
            raise exceptions.AuthenticationFailed(msg)

        return self.authenticate_credentials(token)

    def authenticate_credentials(self, key):
        model = self.get_model()
        try:
            token = model.objects.select_related('user').get(key=key)
        except model.DoesNotExist:
            raise exceptions.AuthenticationFailed(_('Invalid token.'))

        if not token.user.is_active:
            raise exceptions.AuthenticationFailed(_('User inactive or deleted.'))

        return (token.user, token)

    def authenticate_header(self, request):
        return self.keyword


def get_unknown_user():
    user_model = get_user_model()
    unknown_application_username = 'unknown_application_gAjWs4gjuP4F'
    user, create = user_model.objects.get_or_create(username=unknown_application_username)
    if create:
        from django.contrib.auth.models import Group
        application_group, created = Group.objects.get_or_create(name=application_group_name)
        user.groups.add(application_group)

    if not user.is_active:
        raise exceptions.AuthenticationFailed(_('UKUser is inactive'))
    return user


class ApplicationAuthentication(BaseAuthentication):
    """
    JWT based authentication.


    Clients should authenticate by passing the token key in the "Authorization"
    HTTP header, prepended with the string "Bearer ".  For example:


        Authorization: Authenticator <your_jwt_token>
    """

    keyword = 'Authenticator'
    required_group = application_group_name

    def authenticate(self, request):
        auth = get_authorization_header(request).split()
        try:
            if not auth or auth[0].lower() != self.keyword.lower().encode():
                # return None
                msg = _('Invalid token header. No credentials provided.')
                raise exceptions.AuthenticationFailed(msg)

            if len(auth) == 1:
                msg = _('Invalid token header. No credentials provided.')
                logger.info(msg)
                raise exceptions.AuthenticationFailed(msg)
            elif len(auth) > 2:
                msg = _('Invalid token header. Token string should not contain spaces.')
                logger.info(msg)
                raise exceptions.AuthenticationFailed(msg)

            try:
                token = auth[1].decode()
            except UnicodeError:
                msg = _('Invalid token header. Token string should not contain invalid characters.')
                logger.info(msg)
                raise exceptions.AuthenticationFailed(msg)
        except Exception as ex:
            if settings.ALLOW_UNKNOWN_APPLICATION:
                return (get_unknown_user(), None)
            raise ex

        return self.authenticate_credentials(token)

    def authenticate_credentials(self, token):
        try:
            jwt_secret_key = settings.JWT_SECRET_KEY_APPLICATION if hasattr(settings, 'JWT_SECRET_KEY_APPLICATION') else \
                settings.JWT_SECRET_KEY
            payload = jwt.decode(token, jwt_secret_key, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed(_('Token has expired'))
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed(_('Invalid token'))

        user_model = get_user_model()
        try:
            user = user_model.objects.get(email=payload['email'])
        except user_model.DoesNotExist:
            raise exceptions.AuthenticationFailed(_('User not found'))

        if not user.is_active:
            raise exceptions.AuthenticationFailed(_('User is inactive'))
        if not user.groups.filter(name=self.required_group).exists():
            raise exceptions.AuthenticationFailed(_('Invalid User'))

        return (user, token)

    def authenticate_header(self, request):
        return self.keyword
