from django.db import models
from django.contrib.auth.models import User, Group

from django.db.models.signals import post_save
from django.dispatch import receiver

from avtutils.models import UploadFile
from django.utils import timezone
from .utils import parse_apartment_code
from apputils.telecom import detect_carrier, normalize_phone, denormalize_phone, TeleCarrier


class Contact(models.Model):
    id = models.AutoField(primary_key=True)
    owner = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True)

    name = models.CharField(max_length=100, verbose_name="Họ tên", db_index=True)
    phone = models.CharField(max_length=15, verbose_name="Số điện thoại", db_index=True)
    carrier = models.CharField(max_length=50, null=True, blank=True, db_index=True)

    short_name = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tên")
    apartment_code = models.CharField(max_length=100, blank=True, null=True, verbose_name="Mã căn", db_index=True)

    house_address = models.CharField(max_length=100, blank=True, null=True, verbose_name="Địa chỉ nhà", db_index=True)
    floor = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tầng", db_index=True)
    building = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tòa nhà", db_index=True)

    message = models.TextField(blank=True, null=True, verbose_name="Tin nhắn")

    original_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    current_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    target_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    ported_carrier = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Ngày tạo", db_index=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật", db_index=True)

    class Meta:
        ordering = ["-created_at", "-updated_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["name", "phone", "floor", "building", "house_address"], name="unique_contact")
        ]

    def save(self, *args, **kwargs):
        # Chuẩn hóa số điện thoại trước khi lưu
        if self.phone:
            self.phone = normalize_phone(self.phone)
            self.carrier = detect_carrier(self.phone)

        if self.carrier:
            carrier = self.carrier.lower()
            if not self.original_carrier: self.original_carrier = carrier
            if not self.current_carrier:  self.current_carrier = carrier
            if not self.target_carrier:   self.target_carrier = carrier
            # Lấy tên cuối từ fullname
        if self.name:
            self.short_name = self.name.strip().split()[-1]

        # Ghép building + floor + house_address thành apartment_code
        if not self.apartment_code:
            parts = [self.building, self.floor, self.house_address]
            self.apartment_code = "".join([str(p).strip() for p in parts if p])
        elif not self.building and not self.floor and not self.house_address:
            self.building, self.floor, self.house_address = parse_apartment_code(self.apartment_code)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} - {self.phone}"


class ContactCarrierHistory(models.Model):
    contact = models.ForeignKey("Contact", on_delete=models.RESTRICT, related_name="carrier_histories")
    contact_name = models.CharField(max_length=100, verbose_name="Họ tên", db_index=True, default='', null=True,
                                    blank=True)
    original_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    current_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    target_carrier = models.CharField(max_length=50, choices=TeleCarrier.choices, null=True, blank=True)
    ported_carrier = models.BooleanField(default=False)

    checked_at = models.DateTimeField(auto_now_add=True, db_index=True)

    created_at = models.DateTimeField(default=timezone.now, verbose_name="Ngày tạo", db_index=True)
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Ngày cập nhật", db_index=True)

    def __str__(self):
        return f"{self.contact_name} - {self.current_carrier or 'N/A'} ({self.checked_at:%Y-%m-%d %H:%M})"

    def save(self, *args, **kwargs):
        if not self.contact_name and self.contact:  # init contact_name
            self.contact_name = self.contact.name
        super().save(*args, **kwargs)


class ContactFile(models.Model):
    upload_file = models.ForeignKey("avtutils.UploadFile", on_delete=models.RESTRICT, db_index=True)

    owner = models.ForeignKey(User, on_delete=models.RESTRICT, null=True, blank=True, db_index=True)
    file_name = models.CharField(max_length=100, db_index=True)

    processed = models.BooleanField(default=False, db_index=True)
    error = models.CharField(max_length=200, db_index=True, null=True, blank=True, default='')

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [
            models.UniqueConstraint(fields=["upload_file", "owner"], name='ContactFile_unique')
        ]
