# users/models.py
from django.db import models
from django.contrib.auth.hashers import make_password, check_password
from django.core.validators import EmailValidator
import uuid
from roles.models import Role

# Constants
ADMIN_ROLE = 'ADMIN'
USER_ROLE = 'USER'


class User(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, blank=False)
    
    email_validator = EmailValidator(message="Email không hợp lệ")
    email = models.EmailField(
        max_length=255, 
        unique=True, 
        blank=False, 
        validators=[email_validator]
    )
    
    password = models.CharField(max_length=255, blank=False)
    age = models.IntegerField(blank=False)
    
    role = models.ForeignKey(
        Role, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='users'
    )
    
    refresh_token = models.TextField(blank=True, null=True)
    avatar = models.CharField(max_length=255, blank=True, default='')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
        
    def __str__(self):
        return f"{self.name} ({self.email})"
    
    def set_password(self, raw_password):
        """Set password with hash"""
        self.password = make_password(raw_password)
    
    def check_password(self, raw_password):
        """Check if the provided password matches the hashed password"""
        return check_password(raw_password, self.password)
    
    def save(self, *args, **kwargs):
        # Hash password before saving if it's not already hashed
        if self.password and not self.password.startswith(('pbkdf2_sha256$', 'bcrypt$', 'argon2$')):
            self.set_password(self.password)
        super().save(*args, **kwargs)