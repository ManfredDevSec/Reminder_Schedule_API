from django.apps import AppConfig

class RemindersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'reminders'
    
    def ready(self):
        try:
            from .tasks import start_scheduler
            start_scheduler(check_interval=60)  # 60 seconds checks 
        except:
            pass