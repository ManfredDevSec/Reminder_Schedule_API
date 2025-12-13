from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ReminderViewSet, 
    NotificationViewSet, 
    SchedulerView,
    UserRegistrationView 
)

router = DefaultRouter()
router.register(r'reminders', ReminderViewSet, basename='reminder')
router.register(r'notifications', NotificationViewSet, basename='notification')

urlpatterns = [
    path('', include(router.urls)),
    path('scheduler/', SchedulerView.as_view(), name='scheduler'),
    path('register/', UserRegistrationView.as_view(), name='register'),  
]