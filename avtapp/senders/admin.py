from django.contrib import admin
from django.utils import timezone
from .models import Sender, SenderWorker, SenderReport


@admin.register(Sender)
class SenderAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'phone_number', 'ip_address', 'is_active', 'allow_internal', 'allow_external', 'created_at',
        'updated_at', 'SMS_API_URL', 'sender_type', 'x_api_key', 'promotion_internal_sms', 'promotion_external_sms',
        'promotion_call_minutes')
    search_fields = ('name', 'phone_number', 'ip_address', 'description', 'allow_internal', 'allow_external')
    list_filter = ('is_active', 'created_at', 'updated_at', 'allow_internal', 'allow_external')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('is_active',)

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'phone_number', 'description')
        }),
        ('Connection Details', {
            'fields': ('ip_address', 'password', 'SMS_API_URL', 'sender_type', 'x_api_key')
        }),
        ('Status', {
            'fields': (
                'is_active', 'allow_internal', 'allow_external', 'auto_renew', 'switchboard', 'switchboard_message',
                'promotion_package', 'promotion_duration', 'promotion_internal_sms', 'promotion_external_sms',
                'promotion_add_internal_sms', 'promotion_add_external_sms', 'promotion_call_minutes', 'promotion_date')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).order_by('-created_at')


@admin.register(SenderWorker)
class SenderWorkerAdmin(admin.ModelAdmin):
    list_display = ('sender', 'status', 'is_looked', 'lock_in', 'locked_util', 'created_at', 'updated_at')
    search_fields = ('status__phone_number', 'sender__carrier',)
    list_filter = ('status',)
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ()

    def lock_in(self, obj):
        if not obj.is_looked():
            return '-'
        return f'{(obj.locked_util - timezone.now()).seconds} sec' if obj.locked_util > timezone.now() else 'not_working_time'


@admin.register(SenderReport)
class SenderWorkerAdmin(admin.ModelAdmin):
    list_display = ('sender', 'date', 'is_looked', 'count_total', 'count_sent', 'count_fail')
    search_fields = ('status__phone_number', 'sender__carrier',)
    list_filter = []
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ()

    def is_looked(self, obj):
        worker = SenderWorker.objects.filter(sender=obj.sender).first()
        return f'{worker.is_looked()}' if worker else '-'
