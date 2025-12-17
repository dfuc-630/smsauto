import ast
from django.db import models
from contact.models import Contact, normalize_phone
class ProspectList(models.Model):
    id = models.AutoField(primary_key=True)
    name = models.CharField(max_length=255)

    # Danh sách các contact_id (mảng ID, lưu dạng JSON)
    contact_id_list = models.JSONField(default=list, help_text="Danh sách ID của các liên hệ")
    description = models.TextField(blank=True, null=True)
    owner = models.CharField(max_length=100, blank=True, null=True)

    # Thời gian tạo / cập nhật
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "prospect_list"
        # verbose_name = "Danh sách tiềm năng"
        # verbose_name_plural = "Các danh sách tiềm năng"

    def __str__(self):
        return self.name
    def get_phone_numbers(self, normalized: bool = False):
        """
        Trả về danh sách số điện thoại từ các contact_id trong contact_id_list.
        Nếu normalized=True, chuẩn hóa về dạng 0xxxxxxxxx.
        """

        if not self.contact_id_list:
            return []

        contact_ids = self.contact_id_list
        if isinstance(contact_ids, str):
            try:
                contact_ids = ast.literal_eval(contact_ids)
            except Exception:
                contact_ids = []
        if not isinstance(contact_ids, (list, tuple)):
            contact_ids = []

        contact_ids = [int(x) for x in contact_ids if str(x).isdigit()]


        contacts = Contact.objects.filter(id__in=contact_ids)

        phones = []
        for c in contacts:
            if c.phone:
                phone = normalize_phone(c.phone) if normalized else c.phone
                phones.append(phone)

        return phones