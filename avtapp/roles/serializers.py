from rest_framework import serializers
from .models import Role, Permission


class PermissionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Permission
        fields = ['id', 'api_path', 'name', 'method', 'module']


class CreateRoleSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=255, error_messages={'required': 'Name không được để trống'})
    description = serializers.CharField(error_messages={'required': 'Description không được để trống'})
    permissions = serializers.ListField(
        child=serializers.IntegerField(),
        error_messages={
            'required': 'Permission không được để trống',
            'invalid': 'Permission có định dạng là array'
        }
    )

    class Meta:
        model = Role
        fields = ['name', 'description', 'permissions']

    def validate_name(self, value):
        if not value:
            raise serializers.ValidationError('Name không được để trống')
        return value

    def validate_description(self, value):
        if not value:
            raise serializers.ValidationError('Description không được để trống')
        return value

    def validate_permissions(self, value):
        if not isinstance(value, list):
            raise serializers.ValidationError('Permission có định dạng là array')
        if not value:
            raise serializers.ValidationError('Permission không được để trống')
        
        # Validate all permission IDs exist
        existing_permissions = Permission.objects.filter(id__in=value)
        if len(existing_permissions) != len(value):
            raise serializers.ValidationError('Some permissions do not exist')
        
        return value

    def create(self, validated_data):
        permissions_data = validated_data.pop('permissions')
        role = Role.objects.create(**validated_data)
        role.permissions.set(permissions_data)
        return role


class UpdateRoleSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=255, required=False)
    description = serializers.CharField(required=False)
    permissions = serializers.ListField(
        child=serializers.IntegerField(),
        required=False
    )

    class Meta:
        model = Role
        fields = ['name', 'description', 'permissions']

    def validate_permissions(self, value):
        if value is not None:
            if not isinstance(value, list):
                raise serializers.ValidationError('Permission có định dạng là array')
            
            # Validate all permission IDs exist
            if value:  # Only validate if not empty
                existing_permissions = Permission.objects.filter(id__in=value)
                if len(existing_permissions) != len(value):
                    raise serializers.ValidationError('Some permissions do not exist')
        
        return value

    def update(self, instance, validated_data):
        permissions_data = validated_data.pop('permissions', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if permissions_data is not None:
            instance.permissions.set(permissions_data)
        
        instance.save()
        return instance


class RoleSerializer(serializers.ModelSerializer):
    permissions = PermissionSerializer(many=True, read_only=True)

    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'permissions', 'created_by', 'created_at', 'updated_at']


class RoleDetailSerializer(serializers.ModelSerializer):
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = Role
        fields = ['id', 'name', 'description', 'permissions', 'created_by', 'created_at', 'updated_at']

    def get_permissions(self, obj):
        permissions = obj.permissions.all()
        return [
            {
                '_id': permission.id,
                'apiPath': permission.api_path,
                'name': permission.name,
                'method': permission.method,
                'module': permission.module
            }
            for permission in permissions
        ]