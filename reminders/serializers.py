from rest_framework import serializers
from reminders.models import User
from .models import Reminder, Notification
from django.utils import timezone
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email']
        


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Password fields don't match."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user = User.objects.create_user(**validated_data)
        return user

class ReminderSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), 
        source='user', 
        write_only=True
    )
    
    scheduled_date = serializers.DateField(write_only=True)
    scheduled_time = serializers.TimeField(write_only=True)
    
    class Meta:
        model = Reminder
        fields = [
            'id', 'user', 'user_id', 'message', 
            'scheduled_date', 'scheduled_time',
            'scheduled_time_display', 'frequency', 
            'days_of_week', 'end_date', 'max_occurrences',
            'status', 'is_active', 'next_trigger',
            'current_occurrence', 'created_at'
        ]
        read_only_fields = ['scheduled_time_display', 'next_trigger', 
                           'current_occurrence', 'status', 'created_at']
    
    scheduled_time_display = serializers.DateTimeField(source='scheduled_time', read_only=True)
    
    def validate(self, data):
        scheduled_date = data.pop('scheduled_date', None)
        scheduled_time = data.pop('scheduled_time', None)
        
        if scheduled_date and scheduled_time:
            combined = datetime.combine(scheduled_date, scheduled_time)
           
            data['scheduled_time'] = timezone.make_aware(combined)
        
        if 'scheduled_time' in data and data['scheduled_time'] <= timezone.now():
            raise serializers.ValidationError({
                'scheduled_time': 'Scheduled time must be in the future'
            })
        
        if data.get('end_date') and 'scheduled_time' in data:
            if data['end_date'] <= data['scheduled_time']:
                raise serializers.ValidationError({
                    'end_date': 'End date must be after the scheduled time'
                })
        
        return data
    
    def create(self, validated_data):
        reminder = Reminder(**validated_data)
        reminder.calculate_next_trigger()
        reminder.save()
        return reminder

class NotificationSerializer(serializers.ModelSerializer):
    reminder_message = serializers.CharField(source='reminder.message', read_only=True)
    
    class Meta:
        model = Notification
        fields = ['id', 'reminder', 'reminder_message', 'triggered_at', 
                 'delivered', 'delivery_method', 'delivery_time']
        read_only_fields = ['triggered_at']

class ReminderCreateSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=500)
    scheduled_datetime = serializers.DateTimeField()
    frequency = serializers.ChoiceField(
        choices=Reminder.FREQUENCY_CHOICES,
        default=Reminder.NONE
    )
    user_id = serializers.IntegerField()
    
    def create(self, validated_data):
        user_id = validated_data.pop('user_id')
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            raise serializers.ValidationError({'user_id': 'User does not exist'})
        
        return Reminder.objects.create(
            user=user,
            message=validated_data['message'],
            scheduled_time=validated_data['scheduled_datetime'],
            frequency=validated_data['frequency']
        )
        
        