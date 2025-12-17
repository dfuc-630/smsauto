from django.contrib import admin
from .models import ContactFileHeader, Customer, PhoneNumber, EmailAddress, People, PhoneTag, CustomerPhoneTranslate


# Register your models here.

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ["id", "man", "contact", 'title', 'name', 'phone', 'phone_carrier', 'phone_list', 'email', 'valid',
                    'created_at', 'updated_at']
    list_filter = ("valid", 'title')
    search_fields = ('title', "name", 'phone', "email")
    ordering = ("-updated_at",)
    autocomplete_fields = ('man', 'contact', 'owner', 'contact_file')
    # list_editable = ['key', 'verified']
    readonly_fields = ('owner', 'contact_file')
    prefetch_related = ['phonenumber_set']

    def phone_list(self, obj):
        return "| ".join([f'{_}' for _ in obj.phonenumber_set.filter()])


@admin.register(PhoneNumber)
class PhoneNumberAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "phone", 'full_number', 'phone_carrier', 'phone_tags', 'error', 'created_at',
                    'updated_at']
    list_filter = []
    search_fields = ('customer__name', "phone", 'full_number', "phone_carrier", 'error')
    ordering = ("-updated_at",)
    prefetch_related = ['tags']

    # list_editable = ['key', 'verified']
    # readonly_fields = ("created_at", "updated_at")
    def phone_tags(self, obj):
        return "| ".join([f'{_}' for _ in obj.tags.filter()])


@admin.register(EmailAddress)
class EmailAddressAdmin(admin.ModelAdmin):
    list_display = ["id", "customer", "email", 'email_name', 'error', 'created_at', 'updated_at']
    list_filter = []
    search_fields = ('customer__name', "email", 'email_name', 'error')
    ordering = ("-updated_at",)
    # list_editable = ['key', 'verified']
    # readonly_fields = ("created_at", "updated_at")


@admin.register(People)
class PeopleAdmin(admin.ModelAdmin):
    list_display = ["id", "name", 'short_name', 'phone', 'email', 'created_at', 'updated_at']
    list_filter = []
    search_fields = ('name', 'short_name', "phone", 'email')
    ordering = ("-updated_at",)
    # list_editable = ['key', 'verified']
    # readonly_fields = ("created_at", "updated_at")


@admin.register(ContactFileHeader)
class ContactFileHeaderAdmin(admin.ModelAdmin):
    list_display = ["id", "header", "header_hash", 'key', 'verified']
    list_filter = ("verified",)
    search_fields = ("header", 'key', "header_hash")
    ordering = ("-header_hash",)
    list_editable = ['key', 'verified']
    # readonly_fields = ("created_at", "updated_at")


@admin.register(PhoneTag)
class PhoneTagAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "slug", 'category', 'created_at']
    list_filter = ['category']
    search_fields = ("name", 'slug', "category")
    ordering = ("-category",)
    list_editable = []
    readonly_fields = ("slug", "category")


@admin.register(CustomerPhoneTranslate)
class CustomerPhoneTranslateAdmin(admin.ModelAdmin):
    list_display = ["id", "pic", "first_tag", 'update_tag', 'processed', 'has_error', 'error']
    list_filter = ['update_tag', 'processed', 'has_error']
    search_fields = ("pic__email", 'first_tag')
    ordering = ("-created_at",)
    list_editable = []

    # readonly_fields = ("created_at", "updated_at")

    def save_model(self, request, obj, *args, **kwargs):
        if not obj.pk:
            # Only set created_by during creation
            obj.pic = request.user
        super().save_model(request, obj, *args, **kwargs)
