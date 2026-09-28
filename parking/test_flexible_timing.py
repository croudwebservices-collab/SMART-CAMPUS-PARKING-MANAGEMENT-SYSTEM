from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Booking, EntryExitLog, ParkingSlot, ParkingZone, Penalty, Vehicle
from .services import create_booking


class FlexibleTimingTests(TestCase):
    def setUp(self):
        self.day = timezone.localdate()
        self.staff = User.objects.create_user('flexstaff')
        self.staff.profile.role = 'GUARD'
        self.staff.profile.save()
        self.customer = User.objects.create_user('flexcustomer')
        zone = ParkingZone.objects.create(name='Flexible')
        self.slot = ParkingSlot.objects.create(zone=zone, slot_no='01')
        self.vehicle = Vehicle.objects.create(user=self.customer, vehicle_no='FLEX123')
        self.client.force_login(self.staff)

    def booking(self, **changes):
        data = dict(user=self.customer, vehicle=self.vehicle, slot=self.slot,
                    booking_date=self.day, from_time=time(10), to_time=time(12))
        data.update(changes)
        return Booking.objects.create(**data)

    def gate(self, hour, minute=0, action='entry'):
        now = timezone.make_aware(datetime.combine(self.day, time(hour, minute)))
        with patch('parking.views.timezone.localtime', return_value=now):
            return self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': action})

    def test_today_elapsed_start_and_custom_duration_are_accepted(self):
        now = timezone.make_aware(datetime.combine(self.day, time(15)))
        with patch('parking.services.timezone.now', return_value=now):
            booking = create_booking(self.customer, self.vehicle, self.slot, self.day, time(8, 5), time(14, 17))
        self.assertEqual(booking.from_time, time(8, 5))
        self.assertEqual(booking.to_time, time(14, 17))

    def test_early_entry_records_actual_time_and_exit_releases_slot(self):
        booking = self.booking()
        self.gate(8, 25)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'ACTIVE')
        self.assertEqual(timezone.localtime(EntryExitLog.objects.get().entry_time).time(), time(8, 25))
        self.gate(9, action='exit')
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'COMPLETED')
        self.assertFalse(Penalty.objects.exists())

    def test_late_entry_and_penalty_keep_selected_deadline(self):
        booking = self.booking()
        self.gate(13)
        booking.refresh_from_db()
        self.assertEqual(booking.status, 'ACTIVE')
        self.gate(13, 1, action='exit')
        self.assertEqual(Penalty.objects.get().amount, 100)

    def test_current_reservation_preferred_over_expired_reservation(self):
        expired = self.booking(from_time=time(6), to_time=time(7))
        current = self.booking()
        self.gate(11)
        self.assertEqual(EntryExitLog.objects.get().booking, current)
        expired.refresh_from_db()
        self.assertEqual(expired.status, 'BOOKED')

    def test_other_date_does_not_allow_entry(self):
        self.booking(booking_date=self.day + timedelta(days=1))
        self.gate(8)
        self.assertFalse(EntryExitLog.objects.exists())

    def test_occupied_slot_still_prevents_early_entry(self):
        other = User.objects.create_user('insidecustomer')
        vehicle = Vehicle.objects.create(user=other, vehicle_no='INSIDE123')
        self.booking(user=other, vehicle=vehicle, status='ACTIVE')
        pending = self.booking()
        self.gate(8)
        pending.refresh_from_db()
        self.assertEqual(pending.status, 'BOOKED')
        self.assertFalse(EntryExitLog.objects.exists())

    def test_staff_form_accepts_custom_times_and_walkin_name(self):
        response = self.client.post('/book/', {
            'customer': 'New Visitor', 'vehicle_no': 'NEWFLEX', 'vehicle_type': 'CAR',
            'slot': self.slot.pk, 'booking_date': self.day.isoformat(),
            'from_time': '00:01', 'to_time': '23:58',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.get().to_time, time(23, 58))
