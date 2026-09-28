# PURPOSE: Booking business rules and live availability. This layer rechecks conflicts inside a database transaction before saving.
from uuid import uuid4
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from .models import Booking, ParkingSlot, Vehicle

LIVE = ['BOOKED', 'ACTIVE']

# Any time today or on a future date is allowed; keep a positive same-day interval.
def validate_window(day, start, end):
    if start >= end:
        raise ValidationError('End time must be after start time. Book within one day.')
    if day < timezone.localdate():
        raise ValidationError('Please choose today or a future booking date.')

# Find live reservations whose half-open time intervals overlap; adjacent bookings remain allowed.
def overlapping(day, start, end):
    return Booking.objects.filter(booking_date=day, status__in=LIVE, from_time__lt=end, to_time__gt=start)

# Derive availability from bookings; ACTIVE occupancy takes priority over a matching reservation.
def slot_statuses(day=None, start=None, end=None):
    now = timezone.localtime()
    if day is not None:
        reservations = overlapping(day, start, end)
    else:
        reservations = Booking.objects.filter(booking_date=now.date(), status='BOOKED', from_time__lte=now.time(), to_time__gt=now.time())
    reserved = set(reservations.values_list('slot_id', flat=True))
    occupied = set(Booking.objects.filter(status='ACTIVE').values_list('slot_id', flat=True))
    return [{'id': slot.id, 'slot': str(slot), 'slot_no': slot.slot_no, 'zone': slot.zone.name,
             'status': 'OCCUPIED' if slot.id in occupied else 'RESERVED' if slot.id in reserved else 'AVAILABLE'}
            for slot in ParkingSlot.objects.select_related('zone').order_by('zone__name', 'slot_no')]

# Lock the slot, resolve/validate the vehicle, reject conflicts and save the reservation atomically.
@transaction.atomic
def create_booking(customer, vehicle, slot, day, start, end, number='', vehicle_type='CAR'):
    # IMMEDIATE SQLite transactions serialize competing writers; row locks also support PostgreSQL.
    ParkingSlot.objects.select_for_update().get(pk=slot.pk)
    validate_window(day, start, end)
    # Staff may type an existing number or register a new vehicle for this customer.
    if vehicle is None:
        number = ''.join(number.upper().split())
        vehicle = Vehicle.objects.filter(vehicle_no__iexact=number).first()
        # Register a new number only after confirming it is not already stored.
        if vehicle is None:
            vehicle = Vehicle.objects.create(user=customer, vehicle_no=number, vehicle_type=vehicle_type)
    if vehicle.user_id != customer.id or not vehicle.approved:
        raise ValidationError('This vehicle does not belong to the selected customer or is not approved.')
    # Validate slot and customer/vehicle conflicts before committing the reservation.
    conflicts = overlapping(day, start, end)
    if conflicts.filter(slot=slot).exists() or Booking.objects.filter(slot=slot, status='ACTIVE').exists():
        raise ValidationError('This slot is unavailable. Please choose another slot.')
    if conflicts.filter(Q(vehicle=vehicle) | Q(user=customer)).exists():
        raise ValidationError('The customer already has a booking during this time.')
    return Booking.objects.create(user=customer, vehicle=vehicle, slot=slot, booking_date=day, from_time=start, to_time=end)


def resolve_staff_customer(name, number):
    """Resolve known ownership; never merge different people merely by their name."""
    name = ' '.join(name.split())
    customer = User.objects.filter(username=name).first()
    vehicle = Vehicle.objects.select_related('user__profile').filter(vehicle_no__iexact=number).first()
    if customer is None and vehicle is not None:
        owner = vehicle.user
        if name.casefold() == ' '.join(owner.get_full_name().split()).casefold():
            customer = owner
        else:
            raise ValidationError('This vehicle is already registered. Enter its owner name or username.')
    if customer is not None:
        if not customer.is_active or customer.is_superuser or getattr(getattr(customer, 'profile', None), 'role', 'USER') != 'USER':
            raise ValidationError('This customer is not eligible for a booking. Use an active customer or a new visitor name.')
        if vehicle is not None and vehicle.user_id != customer.pk:
            raise ValidationError('This vehicle belongs to a different customer.')
    return customer


@transaction.atomic
def create_staff_booking(name, slot, day, start, end, number, vehicle_type='CAR'):
    name = ' '.join(name.split())
    number = ''.join(number.upper().split())
    if not name or not number:
        raise ValidationError('Enter a customer name and vehicle number.')
    customer = resolve_staff_customer(name, number)
    if customer is None:
        # An internal owner record keeps gate/vehicle relationships intact without a login.
        # A password is deliberately not set; this visitor cannot sign in or reset a password.
        customer = User.objects.create_user(username='walkin_' + uuid4().hex,
                                            first_name=name, password=None)
    return create_booking(customer, None, slot, day, start, end, number, vehicle_type)
