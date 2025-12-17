from django.db import models
from django.contrib.auth.models import User
import json
# from permissions.models import Permission
from django.contrib.auth.models import Permission



class Role(models.Model):
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField()
    permissions = models.ManyToManyField(Permission, blank=True)
    
    # CreatedBy field - store as JSON object
    created_by = models.JSONField(
        null=True, 
        blank=True,
        help_text="JSON object containing _id and email of creator"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

   
    def __str__(self):
        return self.name

    def set_created_by(self, user_id, email):
        """Helper method to set created_by field"""
        self.created_by = {
            '_id': user_id,
            'email': email
        }

    def get_created_by(self):
        """Helper method to get created_by field"""
        return self.created_by if self.created_by else None