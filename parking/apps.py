# PURPOSE: Application startup: register the post-save signal that creates a profile for a new Django user.
from django.apps import AppConfig


# Register app identity, primary-key defaults and startup signal loading.
class ParkingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'parking'
    # Import signal receivers after Django finishes initializing the app.
    def ready(self):
        from . import signals
