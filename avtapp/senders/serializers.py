from rest_framework import serializers
from .models import Sender


class CreateSenderSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=255, error_messages={'required': 'Name không được để trống'})
    phone_number = serializers.CharField(max_length=20, error_messages={'required': 'PhoneNumber không được để trống'})
    ip_address = serializers.CharField(max_length=255, error_messages={'required': 'Ip_address không được để trống'})

    password = serializers.CharField(max_length=255, required=True)
    description = serializers.CharField(error_messages={'required': 'Description không được để trống'})
    is_active = serializers.BooleanField(error_messages={'required': 'Is_active không được để trống'})
    allow_internal = serializers.BooleanField(required=False)
    allow_external = serializers.BooleanField(required=False)
    carrier = serializers.CharField(max_length=50, required=False)

    class Meta:
        model = Sender
        fields = ['name', 'phone_number', 'ip_address', 'password', 'description', 'is_active', 'allow_internal', 'allow_external', 'carrier']

    def validate_name(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('Name phải là string')
        return value

    def validate_phone_number(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('PhoneNumber phải là string')
        return value

    def validate_ip_address(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('Ip_address phải là string')
        return value

    def validate_password(self, value):
        if not isinstance(value, str):
            raise serializers.ValidationError('Password phải là string')
        return value

    def validate_description(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('Description phải là string')
        return value

    def validate_is_active(self, value):
        if not isinstance(value, bool):
            raise serializers.ValidationError('Is_active phải là boolean')
        return value


class UpdateSenderSerializer(serializers.ModelSerializer):
    promotion_date = serializers.DateTimeField(
        required=False, allow_null=True,
        input_formats=[
            "%Y-%m-%dT%H:%M:%S%z",      # 2025-09-16T23:59:00+07:00
            "%Y-%m-%dT%H:%M:%S",        # 2025-09-16T23:59:00
            "%Y-%m-%d %H:%M:%S",        # 2025-09-16 23:59:00
            "%Y-%m-%d",                 # fallback: 2025-09-16
        ]
    )
    promotion_time = serializers.TimeField(
        required=False, allow_null=True, format='%H:%M', input_formats=['%H:%M']
    )

    class Meta:
        model = Sender
        fields = [
            'name', 'phone_number','sender_type', 'ip_address', 'password',
            'description', 'is_active', 'allow_internal', 'allow_external', 'auto_renew',
            'switchboard', 'switchboard_message',
            'carrier','promotion_package', 'promotion_duration' ,'promotion_date', 'promotion_time',
            'promotion_internal_sms', 'promotion_external_sms', 'promotion_add_internal_sms', 'promotion_add_external_sms'
        ]

    def validate_promotion_date(self, value):
        print("Validating promotion_date:", value)
        if value in ("", "null", None):
            return None
        return value


class SenderSerializer(serializers.ModelSerializer):
    promotion_date = serializers.DateTimeField(
        required=False, allow_null=True,
        input_formats=[
            "%Y-%m-%dT%H:%M:%S%z",      # 2025-09-16T23:59:00+07:00
            "%Y-%m-%dT%H:%M:%S",        # 2025-09-16T23:59:00
            "%Y-%m-%d %H:%M:%S",        # 2025-09-16 23:59:00
            "%Y-%m-%d",                 # fallback: 2025-09-16
        ]   
    )
    promotion_time = serializers.TimeField(required=False, allow_null=True, format='%H:%M', input_formats=['%H:%M'])

    class Meta:
        model = Sender
        fields = ['id', 'name', 'sender_type', 'phone_number', 'ip_address', 'password', 'description', 'is_active', 'created_at', 'updated_at', 'allow_internal', 'allow_external', 'auto_renew','switchboard', 'switchboard_message' ,'carrier','promotion_package','promotion_duration' ,'promotion_date', 'promotion_time' , 'promotion_internal_sms', 'promotion_external_sms', 'promotion_add_internal_sms', 'promotion_add_external_sms']