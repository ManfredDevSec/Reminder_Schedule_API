from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
import json
import uuid
from django.contrib.auth.models import AbstractUser

class CustomUser(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
   
    def __str__(self):
        return self.username

class Reminder(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    DAILY = 'daily'
    WEEKLY = 'weekly'
    MONTHLY = 'monthly'
    YEARLY = 'yearly'
    NONE = 'none'
    
    FREQUENCY_CHOICES = [
        (DAILY, 'Daily'),
        (WEEKLY, 'Weekly'),
        (MONTHLY, 'Monthly'),
        (YEARLY, 'Yearly'),
        (NONE, 'None (One-time)'),
    ]
    
    ACTIVE = 'active'
    COMPLETED = 'completed'
    CANCELLED = 'cancelled'
    
    STATUS_CHOICES = [
        (ACTIVE, 'Active'),
        (COMPLETED, 'Completed'),
        (CANCELLED, 'Cancelled'),
    ]
    
   
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='reminders')
    message = models.TextField()
    scheduled_time = models.DateTimeField()
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES, default=NONE)
    
    days_of_week = models.CharField(max_length=50, blank=True, null=True, 
                                   help_text='Comma-separated days (0-6 where 0=Monday)')
    end_date = models.DateTimeField(null=True, blank=True, 
                                   help_text='When to stop repeating')
    max_occurrences = models.PositiveIntegerField(default=0, 
                                                 help_text='0 = unlimited')
    current_occurrence = models.PositiveIntegerField(default=0)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=ACTIVE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_triggered = models.DateTimeField(null=True, blank=True)
    next_trigger = models.DateTimeField(null=True, blank=True)
    
    
    is_active = models.BooleanField(default=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.message[:50]}"
    
    def save(self, *args, **kwargs):
        if self.status == self.ACTIVE and self.is_active:
            self.calculate_next_trigger()
        super().save(*args, **kwargs)
    
    def calculate_next_trigger(self):
        if not self.scheduled_time:
            return
        
        now = timezone.now()
        
        if self.frequency == self.NONE:
            self.next_trigger = self.scheduled_time if self.scheduled_time > now else None
            return
        
        base_time = self.last_triggered or self.scheduled_time
        if not base_time:
            return
        
        next_time = base_time
        
        while next_time <= now or next_time == base_time:
            if self.frequency == self.DAILY:
                next_time += timedelta(days=1)
            elif self.frequency == self.WEEKLY:
                next_time += timedelta(weeks=1)
            elif self.frequency == self.MONTHLY:
                # Add approximately one month
                next_time = self.add_months(next_time, 1)
            elif self.frequency == self.YEARLY:
                next_time = self.add_months(next_time, 12)
        
        self.next_trigger = next_time
    
    def add_months(self, source_date, months):
        month = source_date.month - 1 + months
        year = source_date.year + month // 12
        month = month % 12 + 1
        day = min(source_date.day, [31,
            29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
            31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1])
        return datetime(year, month, day, source_date.hour, source_date.minute, 
                       source_date.second, tzinfo=source_date.tzinfo)
    
    def trigger(self):
        self.last_triggered = timezone.now()
        self.current_occurrence += 1
        
        if (self.end_date and self.last_triggered >= self.end_date) or \
           (self.max_occurrences > 0 and self.current_occurrence >= self.max_occurrences):
            self.status = self.COMPLETED
            self.is_active = False
            self.next_trigger = None
        else:
            self.calculate_next_trigger()
        
        self.save()
        return self
    
    def to_dict(self):
        return {
            'id': self.id,
            'message': self.message,
            'scheduled_time': self.scheduled_time.isoformat(),
            'frequency': self.frequency,
            'status': self.status,
            'next_trigger': self.next_trigger.isoformat() if self.next_trigger else None,
            'current_occurrence': self.current_occurrence,
        }


class Notification(models.Model):
    id = models.UUIDField(primary_key=True, editable=False, default=uuid.uuid4)
    reminder = models.ForeignKey(Reminder, on_delete=models.CASCADE, related_name='notifications')
    triggered_at = models.DateTimeField(auto_now_add=True)
    delivered = models.BooleanField(default=False)
    delivery_method = models.CharField(max_length=50, default='system')
    delivery_time = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-triggered_at']
    
    def __str__(self):
        return f"Notification for {self.reminder} at {self.triggered_at}"
    
    