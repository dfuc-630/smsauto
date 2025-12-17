from django.contrib import admin
from .models import ProspectList


@admin.register(ProspectList)
class ProspectListAdmin(admin.ModelAdmin):
    # Các cột hiển thị trong danh sách
    list_display = ("id", "name", "owner", "created_at", "updated_at")

    # Các trường được tìm kiếm
    search_fields = ("name", "owner", "description")

    # Các bộ lọc bên phải
    list_filter = ("owner", "created_at")

    # Các trường chỉ đọc
    readonly_fields = ("created_at", "updated_at")

    # Trình bày bố cục form chi tiết
    fieldsets = (
        ("Thông tin chính", {
            "fields": ("name", "description", "owner")
        }),
        ("Danh sách liên hệ", {
            "fields": ("contact_id_list",),
            "description": "Danh sách các ID liên hệ được lưu dưới dạng JSON."
        }),
        ("Thời gian", {
            "fields": ("created_at", "updated_at")
        }),
    )

    # Thứ tự mặc định (mới nhất trước)
    ordering = ("-created_at",)

    # Hiển thị đẹp dữ liệu JSON
    def formatted_contact_list(self, obj):
        """Hiển thị ngắn gọn JSON contact_id_list"""
        if isinstance(obj.contact_id_list, list):
            return ", ".join(map(str, obj.contact_id_list[:5])) + (
                "..." if len(obj.contact_id_list) > 5 else ""
            )
        return str(obj.contact_id_list)

    formatted_contact_list.short_description = "Contact IDs"

