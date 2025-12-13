from django.contrib import admin
from django.utils import timezone
from datetime import timedelta
from .models import Reminder, Notification, CustomUser

@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ('id', 'username', 'email')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'reminder_message', 'triggered_at', 'delivered', 'delivery_method')
    list_filter = ('delivered', 'delivery_method', 'triggered_at')
    search_fields = ('reminder__message',)
    ordering = ('-triggered_at',)
    
    def reminder_message(self, obj):
        return obj.reminder.message[:50]
    reminder_message.short_description = 'Reminder Message'


@admin.register(Reminder)
class ReminderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'short_message', 'scheduled_time', 'frequency', 
                   'status', 'next_trigger', 'is_active')
    list_filter = ('status', 'frequency', 'is_active', 'created_at')
    search_fields = ('message', 'user__username')
    ordering = ('-next_trigger',)
    actions = ['trigger_selected', 'cancel_selected', 'activate_selected']
    
    def short_message(self, obj):
        return obj.message[:50] + '...' if len(obj.message) > 50 else obj.message
    short_message.short_description = 'Message'
    
    def trigger_selected(self, request, queryset):
        for reminder in queryset:
            reminder.trigger()
        self.message_user(request, f"{queryset.count()} reminders triggered.")
    trigger_selected.short_description = "Trigger selected reminders"
    
    def cancel_selected(self, request, queryset):
        queryset.update(status=Reminder.CANCELLED, is_active=False, next_trigger=None)
        self.message_user(request, f"{queryset.count()} reminders cancelled.")
    cancel_selected.short_description = "Cancel selected reminders"
    
    def activate_selected(self, request, queryset):
        for reminder in queryset:
            reminder.status = Reminder.ACTIVE
            reminder.is_active = True
            reminder.calculate_next_trigger()
            reminder.save()
        self.message_user(request, f"{queryset.count()} reminders activated.")
    activate_selected.short_description = "Activate selected reminders"
    
    fieldsets = (
        ('Basic Info', {
            'fields': ('user', 'message', 'scheduled_time', 'frequency')
        }),
        ('Advanced Settings', {
            'fields': ('days_of_week', 'end_date', 'max_occurrences'),
            'classes': ('collapse',)
        }),
        ('Status & Tracking', {
            'fields': ('status', 'is_active', 'current_occurrence', 
                      'last_triggered', 'next_trigger')
        }),
    )
    
    readonly_fields = ('last_triggered', 'next_trigger', 'current_occurrence')