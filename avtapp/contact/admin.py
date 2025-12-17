from django.contrib import admin
from .models import Contact, ContactCarrierHistory, ContactFile


class ContactCarrierHistoryInline(admin.TabularInline):
    model = ContactCarrierHistory
    extra = 1
    readonly_fields = ("checked_at",)


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "short_name", "apartment_code", "phone", "carrier", "house_address", "floor",
                    "building", "created_at"]
    list_filter = ("carrier", "created_at")
    search_fields = ("name", "phone", "carrier", "house_address", "building")
    ordering = ("-created_at",)
    readonly_fields = ("created_at", "updated_at")

    inlines = [ContactCarrierHistoryInline]


@admin.register(ContactFile)
class ContactFileAdmin(admin.ModelAdmin):
    list_display = ["id", "owner", "upload_file", 'processed', 'error', "updated_at", "created_at"]
    list_filter = ("processed",)
    search_fields = ("file_name", 'error', "upload_file__name", "upload_file__owner__email")
    ordering = ("-updated_at",)
    list_editable = ('processed', 'error',)
    readonly_fields = ("created_at", "updated_at")
