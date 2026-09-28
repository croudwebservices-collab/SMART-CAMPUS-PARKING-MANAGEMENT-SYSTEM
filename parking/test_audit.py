# PURPOSE: Audit regressions: protect gate approval checks, customer filtering, booking reference search and late-exit charging.
"""Regression cases for issues found during the September 2026 project audit."""
from datetime import datetime, time, timedelta
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.utils import timezone

from .models import Booking, EntryExitLog, ParkingSlot, ParkingZone, Penalty, Vehicle


# Reproduce and guard the business-rule issues found in this audit.
class AuditRegressionTests(TestCase):
    """Exercise denied gate entry, account filtering, search, and late checkout."""

    # Create shared test fixtures in Django's isolated test database.
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user('auditcustomer')
        cls.inactive = User.objects.create_user('inactivecustomer', is_active=False)
        cls.admin = User.objects.create_superuser('auditadmin', email='admin@example.com', password=None)
        cls.staff = User.objects.create_user('auditstaff')
        cls.staff.profile.role = 'GUARD'
        cls.staff.profile.save()
        zone = ParkingZone.objects.create(name='Audit zone')
        cls.slot = ParkingSlot.objects.create(zone=zone, slot_no='01')
        cls.vehicle = Vehicle.objects.create(user=cls.customer, vehicle_no='AUDIT123')
        cls.day = timezone.localdate() + timedelta(days=1)
        cls.booking = Booking.objects.create(user=cls.customer, vehicle=cls.vehicle,
            slot=cls.slot, booking_date=cls.day, from_time=time(10), to_time=time(11))

    # Simulate staff check-in at a fixed time inside the test reservation window.
    def enter(self):
        """Simulate a staff arrival inside the reservation window."""
        self.client.force_login(self.staff)
        now = timezone.make_aware(datetime.combine(self.day, time(10, 15)))
        with patch('parking.views.timezone.localtime', return_value=now):
            return self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'entry'})

    # Regression check: unapproved vehicle cannot enter.
    def test_unapproved_vehicle_cannot_enter(self):
        self.vehicle.approved = False
        self.vehicle.save()
        self.enter()
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'BOOKED')
        self.assertFalse(EntryExitLog.objects.exists())

    # Regression check: inactive customer cannot enter.
    def test_inactive_customer_cannot_enter(self):
        self.customer.is_active = False
        self.customer.save()
        self.enter()
        self.assertFalse(EntryExitLog.objects.exists())

    # Regression check: directory excludes superusers and inactive accounts.
    def test_directory_excludes_superusers_and_inactive_accounts(self):
        self.client.force_login(self.staff)
        response = self.client.get('/people/')
        self.assertEqual(list(response.context['people']), [self.customer])

    # Regression check: report customer count matches dashboard.
    def test_report_customer_count_matches_dashboard(self):
        self.client.force_login(self.admin)
        report = self.client.get('/reports/')
        dashboard = self.client.get('/dashboard/')
        self.assertEqual(report.context['total_users'], dashboard.context['users_count'])

    # Regression check: booking reference search finds booking.
    def test_booking_reference_search_finds_booking(self):
        self.client.force_login(self.customer)
        for reference in [f'PE-{self.booking.pk:06d}', f'#PE-{self.booking.pk:06d}']:
            with self.subTest(reference=reference):
                response = self.client.get('/bookings/', {'q': reference})
                self.assertEqual(list(response.context['bookings']), [self.booking])

    # Regression check: booking reference search keeps owner scope.
    def test_booking_reference_search_keeps_owner_scope(self):
        outsider = User.objects.create_user('auditoutsider')
        self.client.force_login(outsider)
        response = self.client.get('/bookings/', {'q': f'PE-{self.booking.pk:06d}'})
        self.assertEqual(list(response.context['bookings']), [])

    # Regression check: staff cannot book for superuser with default profile.
    def test_staff_cannot_book_for_superuser_with_default_profile(self):
        self.client.force_login(self.staff)
        response = self.client.post('/book/', {'customer': self.admin.username,
            'vehicle_no': 'ADMIN123', 'vehicle_type': 'CAR', 'slot': self.slot.pk,
            'booking_date': self.day.isoformat(), 'from_time': '12:00', 'to_time': '13:00'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('customer', response.context['form'].errors)
        self.assertFalse(Vehicle.objects.filter(vehicle_no='ADMIN123').exists())

    # Regression check: late checkout rounds up and cannot charge twice.
    def test_late_checkout_rounds_up_and_cannot_charge_twice(self):
        self.enter()
        now = timezone.make_aware(datetime.combine(self.day, time(12, 1)))
        with patch('parking.views.timezone.localtime', return_value=now):
            for _ in range(2):
                self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'exit'})
        self.assertEqual(Penalty.objects.count(), 1)
        self.assertEqual(Penalty.objects.get().amount, 100)

    # Regression check: withdrawn approval does not prevent checkout.
    def test_withdrawn_approval_does_not_prevent_checkout(self):
        self.enter()
        self.vehicle.approved = False
        self.vehicle.save()
        now = timezone.make_aware(datetime.combine(self.day, time(10, 30)))
        with patch('parking.views.timezone.localtime', return_value=now):
            self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'exit'})
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'COMPLETED')

    # Regression check: staff booking requires vehicle number.
    def test_staff_booking_requires_vehicle_number(self):
        self.client.force_login(self.staff)
        response = self.client.post('/book/', {'customer': self.customer.username,
            'vehicle_type': 'CAR', 'slot': self.slot.pk, 'booking_date': self.day.isoformat(),
            'from_time': '12:00', 'to_time': '13:00'})
        self.assertIn('vehicle_no', response.context['form'].errors)
