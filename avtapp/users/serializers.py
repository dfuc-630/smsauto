# users/serializers.py
from rest_framework import serializers
from .models import User, Role
import uuid

class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ['id', 'name']

class CreateUserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['name', 'email', 'password', 'age', 'role']
        extra_kwargs = {
            'name': {'error_messages': {'blank': 'Name không được để trống'}},
            'email': {'error_messages': {'blank': 'Email không được để trống'}},
            'password': {'error_messages': {'blank': 'Password không được để trống'}, 'write_only': True},
            'age': {'error_messages': {'blank': 'Age không được để trống'}},
        }
    
    def validate_role(self, value):
        """Validate role is a valid UUID"""
        try:
            uuid.UUID(value)
            if not Role.objects.filter(id=value).exists():
                raise serializers.ValidationError('Role không tồn tại')
            return value
        except ValueError:
            raise serializers.ValidationError('Role có định dạng là UUID')

class RegisterUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['name', 'email', 'password', 'age']
        extra_kwargs = {
            'name': {'error_messages': {'blank': 'Name không được để trống'}},
            'email': {'error_messages': {'blank': 'Email không được để trống', 'invalid': 'Email không được đúng định dạng'}},
            'password': {'error_messages': {'blank': 'Password không được để trống'}, 'write_only': True},
            'age': {'error_messages': {'blank': 'Age không được để trống'}},
        }

class UpdateUserSerializer(serializers.ModelSerializer):
    role = serializers.CharField(required=False)
    
    class Meta:
        model = User
        fields = ['name', 'email', 'password', 'age', 'role']
        extra_kwargs = {
            'name': {'required': False},
            'email': {'required': False},
            'password': {'required': False, 'write_only': True},
            'age': {'required': False},
            'role': {'required': False},
        }
    
    def validate_role(self, value):
        """Validate role is a valid UUID if provided"""
        if value:
            try:
                uuid.UUID(value)
                if not Role.objects.filter(id=value).exists():
                    raise serializers.ValidationError('Role không tồn tại')
                return value
            except ValueError:
                raise serializers.ValidationError('Role có định dạng là UUID')
        return value

class UserSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'age', 'role', 'avatar', 'created_at', 'updated_at']

class UserDetailSerializer(serializers.ModelSerializer):
    role = RoleSerializer(read_only=True)
    permissions = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ['id', 'name', 'email', 'age', 'role', 'avatar', 'permissions', 'created_at', 'updated_at']
    
    def get_permissions(self, obj):
        """Get user permissions based on role - placeholder for future implementation"""
        # This would be implemented when you add permissions system
        return []