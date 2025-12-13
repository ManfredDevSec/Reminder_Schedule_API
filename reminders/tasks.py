import threading
import time
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Reminder, Notification


scheduler_running = False
scheduler_thread = None

def check_and_trigger_reminders():
    now = timezone.now()
    
    due_reminders = Reminder.objects.filter(
        status=Reminder.ACTIVE,
        is_active=True,
        next_trigger__lte=now
    )
    
    triggered_count = 0
    
    for reminder in due_reminders:
        try:
            notification = Notification.objects.create(
                reminder=reminder,
                delivered=True,
                delivery_method='system',
                delivery_time=now
            )
            
            reminder.trigger()
            
            print(f"Triggered reminder: {reminder.message}")
            triggered_count += 1
            
        except Exception as e:
            print(f"Error triggering reminder {reminder.id}: {e}")
    
    return triggered_count

def scheduler_loop(check_interval=60):
    global scheduler_running
    
    while scheduler_running:
        try:
            check_and_trigger_reminders()
        except Exception as e:
            print(f"Scheduler error: {e}")
        
        time.sleep(check_interval)

def start_scheduler(check_interval=60):
    global scheduler_running, scheduler_thread
    
    if scheduler_running:
        return False
    
    scheduler_running = True
    scheduler_thread = threading.Thread(
        target=scheduler_loop,
        args=(check_interval,),
        daemon=True
    )
    scheduler_thread.start()
    scheduler_thread.last_check = timezone.now()
    
    print(f"Scheduler started with {check_interval} second interval")
    return True

def stop_scheduler():
    global scheduler_running
    
    scheduler_running = False
    print("Scheduler stopped")
    return True