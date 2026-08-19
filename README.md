# Reminder_Schedule_API
A Django REST Framework application for setting and managing reminders with scheduling functionality



## CORE FEATURES:
    -Set reminder messages
    
    -Choose notification times

    -Specify repetition patterns

    -Automatically receive reminders when scheduled


## API ENDPOINTS:

    -POST /api/token/ - Get JWT token

    -GET /api/reminders/ - List reminders

    -POST /api/reminders/ - Create reminder

    -GET /api/reminders/upcoming/ - Get upcoming reminders

    -GET /api/reminders/due/ - Get due reminders

    -POST /api/reminders/{id}/trigger/ - Trigger reminder manually

    -POST /api/reminders/{id}/cancel/ - Cancel reminder manually

    -GET /api/scheduler/ - Check scheduler status

