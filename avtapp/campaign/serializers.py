# serializers.py
from rest_framework import serializers
from .models import Campaign
from django.core.validators import RegexValidator
import re

class CreateCampaignSerializer(serializers.ModelSerializer):
    phone_validator = RegexValidator(
        regex=r'^(0?\d{9})$',
        message="Số điện thoại không hợp lệ"
    )
    
    name = serializers.CharField(max_length=255, error_messages={
        'blank': 'Name không được để trống',
        'required': 'Name không được để trống'
    })
    
    message = serializers.CharField(error_messages={
        'blank': 'Message không được để trống',
        'required': 'Message không được để trống'
    })
    
    sender_phone = serializers.CharField(
        max_length=20,
        validators=[phone_validator],
        error_messages={
            'blank': 'SenderPhone không được để trống',
            'required': 'SenderPhone không được để trống'
        }
    )
    
    delay_ms = serializers.IntegerField(
        error_messages={'required': 'DelayMs không được để trống'}
    )
    
    scheduled_at = serializers.DateTimeField(
        required=False, 
        allow_null=True,
        error_messages={'invalid': 'ScheduledAt phải là định dạng ngày hợp lệ'}
    )
    
    phone_numbers = serializers.ListField(
        child=serializers.CharField(max_length=20),
        required=False
    )
    
    stop_when_failed = serializers.BooleanField(
        required=False,
        default=False
    )

    continue_when_failed = serializers.BooleanField(
        required=False,
        default=False
    )

    class Meta:
        model = Campaign
        fields = ['name', 'message', 'phone_numbers', 'sender_phone', 'status', 'delay_ms', 'scheduled_at', 'stop_when_failed', 'continue_when_failed', 'allowed_carrier']
        extra_kwargs = {
            'status': {'required': False}
        }

class UpdateCampaignSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = ['name', 'message', 'phone_numbers', 'sender_phone', 'status', 'delay_ms', 'scheduled_at']
        extra_kwargs = {
            'name': {'required': False},
            'message': {'required': False},
            'phone_numbers': {'required': False},
            'sender_phone': {'required': False},
            'status': {'required': False},
            'delay_ms': {'required': False},
            'scheduled_at': {'required': False}
        }

class SendSingleSMSSerializer(serializers.Serializer):
    phone = serializers.CharField(
        max_length=20,
        error_messages={'required': 'Phone không được để trống'}
    )
    
    message = serializers.CharField(
        error_messages={
            'blank': 'Message không được để trống',
            'required': 'Message không được để trống'
        }
    )
    
    sender_phone = serializers.CharField(
        max_length=20,
        error_messages={
            'blank': 'SenderPhone không được để trống',
            'required': 'SenderPhone không được để trống'
        }
    )

class CheckBalanceSerializer(serializers.Serializer):
    sender_phone = serializers.CharField(
        max_length=20,
        error_messages={
            'blank': 'SenderPhone không được để trống',
            'required': 'SenderPhone không được để trống'
        }
    )

class CampaignResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campaign
        fields = '__all__'