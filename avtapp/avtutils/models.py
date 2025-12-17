from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User, Group
from ckeditor.fields import RichTextField
import uuid
import requests
from django.core.files.base import ContentFile
import hashlib
from .constant import application_group_name
from django.db.models.signals import post_save, post_init
from .models_enum import Language


# Create your models here.

class SoftDeleteManager(models.Manager):
    def get_queryset(self):
        return super(SoftDeleteManager, self).get_queryset().filter(soft_delete=False)


class UserConfig(models.Model):
    user = models.OneToOneField(User, on_delete=models.RESTRICT, db_index=True)

    last_login = models.DateTimeField(default=timezone.now, db_index=True)
    user_created_date = models.DateTimeField(default=timezone.now, db_index=True)

    timezone = models.CharField(max_length=50, null=True, blank=True, db_index=True, default='Asia/Ho_Chi_Minh')
    language = models.CharField(max_length=255, db_index=True, default='en')

    previous_last_login = None

    @staticmethod
    def post_save(sender, instance, created, **kwargs):
        # if instance.previous_last_login != instance.last_login or created:
        #     user_do_login()
        pass

    @staticmethod
    def remember_state(sender, instance, **kwargs):
        instance.previous_last_login = instance.last_login


post_save.connect(UserConfig.post_save, sender=UserConfig)
post_init.connect(UserConfig.remember_state, sender=UserConfig)


class Template(models.Model):
    name = models.CharField(max_length=255, db_index=True)
    text = RichTextField(blank=True, null=True)
    args = models.CharField(max_length=255, default='', db_index=True, blank=True)
    args_required = models.CharField(max_length=255, default='', db_index=True, blank=True)
    language = models.CharField(choices=Language.choices, max_length=20, default=Language.eng)

    last_update = models.DateTimeField(auto_now=True, db_index=True)
    create_time = models.DateTimeField(default=timezone.now, db_index=True)

    def __str__(self):
        return self.name


class UploadFile(models.Model):
    name = models.CharField(max_length=100, null=True, blank=True, db_index=True)
    owner = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True, db_index=True)
    hash = models.CharField(max_length=255, null=True, blank=True, db_index=True, default='')
    file = models.FileField(upload_to='files', blank=True, null=True, db_index=True)

    last_update = models.DateTimeField(auto_now=True, db_index=True)
    create_time = models.DateTimeField(default=timezone.now, db_index=True)

    def __str__(self):
        return f'{self.file}'


class PiplineConfiguration(models.Model):
    name = models.CharField(max_length=255)
    attributes = models.JSONField()
    created_on = models.DateTimeField(default=timezone.now)
    modified_on = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f'{self.name}'


class ApplicationManager(models.Manager):
    def get_queryset(self):
        return super(ApplicationManager, self).get_queryset().filter(groups__name=application_group_name)


class Application(User):
    objects = ApplicationManager()

    def save(self, *args, **kwargs):
        application_group = Group.objects.filter(name=application_group_name).first()
        # add group into an application if it is not there
        if not self.groups.exists(application_group):
            self.groups.add(application_group)

        super(Application, self).save(*args, **kwargs)

    class Meta:
        proxy = True
        db_table = User.objects.model._meta.db_table
