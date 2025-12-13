from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from django.utils import timezone
from datetime import datetime, timedelta
from django.shortcuts import get_object_or_404
import threading
import time

from .models import Reminder, Notification
from .serializers import (
    ReminderSerializer, 
    NotificationSerializer,
    ReminderCreateSerializer,UserRegistrationSerializer
)
from .tasks import check_and_trigger_reminders


 

class UserRegistrationView(generics.CreateAPIView):
    serializer_class = UserRegistrationSerializer
    permission_classes = []  
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        
        return Response({
            'message': 'User registered successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email
            }
        }, status=status.HTTP_201_CREATED)


class ReminderViewSet(viewsets.ModelViewSet):
    serializer_class = ReminderSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated:
            return Reminder.objects.filter(user=user)
        return Reminder.objects.none()
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=False, methods=['get'])
    def upcoming(self, request):
        reminders = self.get_queryset().filter(
            status=Reminder.ACTIVE,
            next_trigger__gte=timezone.now()
        ).order_by('next_trigger')[:10]
        
        serializer = self.get_serializer(reminders, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def due(self, request):
        now = timezone.now()
        due_reminders = self.get_queryset().filter(
            status=Reminder.ACTIVE,
            is_active=True,
            next_trigger__lte=now
        )
        
        serializer = self.get_serializer(due_reminders, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def trigger(self, request, pk=None):
        reminder = self.get_object()
        if reminder.status != Reminder.ACTIVE:
            return Response(
                {'error': 'Reminder is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        notification = Notification.objects.create(
            reminder=reminder,
            delivered=True,
            delivery_method='manual'
        )
        
        reminder.trigger()
        
        return Response({
            'message': 'Reminder triggered successfully',
            'reminder': ReminderSerializer(reminder).data,
            'notification': NotificationSerializer(notification).data
        })
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        reminder = self.get_object()
        reminder.status = Reminder.CANCELLED
        reminder.is_active = False
        reminder.next_trigger = None
        reminder.save()
        
        return Response({
            'message': 'Reminder cancelled successfully',
            'reminder': ReminderSerializer(reminder).data
        })

class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(
            reminder__user=self.request.user
        ).select_related('reminder')

class SchedulerView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from .tasks import scheduler_thread, scheduler_running
        
        return Response({
            'scheduler_running': scheduler_running,
            'check_interval': 60,  # seconds
            'last_check': getattr(scheduler_thread, 'last_check', None) if scheduler_thread else None
        })
    
    def post(self, request):
        from .tasks import check_and_trigger_reminders
        
        triggered_count = check_and_trigger_reminders()
        
        return Response({
            'message': f'Checked and triggered {triggered_count} reminders',
            'triggered': triggered_count
        })
        
        