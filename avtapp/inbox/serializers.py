from rest_framework import serializers
from .models import Inbox


class CreateInboxSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=20, error_messages={'required': 'Phone không được để trống'})
    content = serializers.CharField(error_messages={'required': 'Content không được để trống'})
    received_at = serializers.DateTimeField(error_messages={'invalid': 'ReceivedAt phải là định dạng ngày hợp lệ'})
    received_phone = serializers.CharField(max_length=20, error_messages={'required': 'ReceivedPhone không được để trống'})

    class Meta:
        model = Inbox
        fields = ['phone', 'content', 'received_at', 'received_phone']

    def validate_phone(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('Phone phải là string')
        return value

    def validate_content(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('Content phải là string')
        return value

    def validate_received_phone(self, value):
        if not value or not isinstance(value, str):
            raise serializers.ValidationError('ReceivedPhone phải là string')
        return value


class UpdateInboxSerializer(serializers.ModelSerializer):
    phone = serializers.CharField(max_length=20, required=False)
    content = serializers.CharField(required=False)
    received_at = serializers.DateTimeField(required=False)
    received_phone = serializers.CharField(max_length=20, required=False)

    class Meta:
        model = Inbox
        fields = ['phone', 'content', 'received_at', 'received_phone']

def normalize_phone(phone: str) -> str:
    """
    Chuẩn hóa số điện thoại về dạng 0xxxxxxxxx
    """
    if not phone:
        return phone
    phone = phone.strip()
    if phone.startswith('+84'):
        # +84919168622 -> 0919168622
        return '0' + phone[3:]
    elif phone.startswith('84') and len(phone) > 9:
        # 84919168622 -> 0919168622
        return '0' + phone[2:]
    return phone
from contact.models import Contact
class InboxSerializer(serializers.ModelSerializer):
    contact_name = serializers.SerializerMethodField()
    apartment_code = serializers.SerializerMethodField()
    class Meta:
        model = Inbox
        fields = ['id', 'phone', 'contact_name', 'apartment_code', 'content', 'received_phone', 'received_at', 'created_at', 'updated_at']

    def get_contact_name(self, obj):
        normalized_phone = normalize_phone(obj.phone)
        contact = Contact.objects.filter(phone=normalized_phone).first()
        return contact.name if contact else None
    def get_apartment_code(self, obj):
        normalized_phone = normalize_phone(obj.phone)
        contact = Contact.objects.filter(phone=normalized_phone).first()
        return contact.apartment_code if contact else None



class FetchFromPythonSerializer(serializers.Serializer):
    received_phone = serializers.CharField(max_length=20, required=True)