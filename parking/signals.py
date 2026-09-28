# PURPOSE: User lifecycle hook: every newly created account receives a default customer profile.
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile
# Create the default profile only when a User is first saved.
@receiver(post_save,sender=User)
def create_profile(sender,instance,created,**kwargs):
    if created: Profile.objects.get_or_create(user=instance)
