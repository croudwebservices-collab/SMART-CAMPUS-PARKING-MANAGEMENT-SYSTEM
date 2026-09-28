# PURPOSE: Idempotent setup command: add missing profiles and example zones/spaces without resetting existing records or passwords.
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.db import transaction
from parking.models import ParkingZone, ParkingSlot, Profile

# Expose initial parking setup through manage.py setup_parking.
class Command(BaseCommand):
    help = 'Create initial zones and spaces without replacing existing records or creating passwords.'

    # Backfill missing profiles and create the example zones/spaces with get_or_create for safe reruns.
    @transaction.atomic
    def handle(self, *args, **options):
        for user in User.objects.filter(profile__isnull=True):
            Profile.objects.create(user=user, role='ADMIN' if user.is_superuser else 'USER')
        for name, kind in [('Zone A', 'Car parking'), ('Zone B', 'Two-wheeler parking')]:
            zone, _ = ParkingZone.objects.get_or_create(name=name, defaults={'zone_type': kind})
            for number in range(1, 13):
                ParkingSlot.objects.get_or_create(zone=zone, slot_no=f'{number:02d}')
        self.stdout.write(self.style.SUCCESS('Parking ready. Create your admin with: python manage.py createsuperuser'))
