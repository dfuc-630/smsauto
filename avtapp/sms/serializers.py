# sms/serializers.py
from rest_framework import serializers
from .models import Sms

class CreateSmsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sms
        fields = ['campaign_id', 'phone_number', 'sender_phone', 'status', 'message', 'sent_at']
        extra_kwargs = {
            'phone_number': {'error_messages': {'blank': 'PhoneNumber không được để trống'}},
            'sender_phone': {'error_messages': {'blank': 'SenderPhone không được để trống'}},
            'message': {'error_messages': {'blank': 'Message không được để trống'}},
        }

class UpdateSmsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Sms
        fields = ['campaign_id', 'phone_number', 'sender_phone', 'status', 'message', 'sent_at']
        extra_kwargs = {
            'campaign_id': {'required': False},
            'phone_number': {'required': False},
            'sender_phone': {'required': False},
            'status': {'required': False},
            'message': {'required': False},
            'sent_at': {'required': False},
        }
from contact.models import Contact, normalize_phone
class SmsSerializer(serializers.ModelSerializer):
    apartment_code = serializers.SerializerMethodField()
    class Meta:
        model = Sms
        fields = '__all__'

    def get_apartment_code(self, obj):
        normalized_phone = normalize_phone(obj.phone_number)
        contact = Contact.objects.filter(phone=normalized_phone).first()
        return contact.apartment_code if contact else None
