# PURPOSE: Existing isolated regression suite: booking rules, role access, gate operations, PDF privacy, password recovery and dashboards.
from datetime import timedelta, time
from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Profile, ParkingZone, ParkingSlot, Vehicle, Booking, EntryExitLog
from .services import create_booking, slot_statuses

# Check reservation rules, role isolation, registration and gate transitions.
class ParkingFlowTests(TestCase):
    # Create shared test fixtures in Django's isolated test database.
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user('customer', password='strong-test-password')
        cls.other = User.objects.create_user('other', password='strong-test-password')
        cls.staff = User.objects.create_user('staff', password='strong-test-password')
        cls.admin = User.objects.create_user('manager', password='strong-test-password')
        Profile.objects.filter(user=cls.staff).update(role='GUARD')
        Profile.objects.filter(user=cls.admin).update(role='ADMIN')
        cls.zone = ParkingZone.objects.create(name='A')
        cls.slot = ParkingSlot.objects.create(zone=cls.zone, slot_no='01')
        cls.slot2 = ParkingSlot.objects.create(zone=cls.zone, slot_no='02')
        cls.vehicle = Vehicle.objects.create(user=cls.customer, vehicle_no='DL01AB1234')
        cls.vehicle2 = Vehicle.objects.create(user=cls.other, vehicle_no='DL02AB1234')
        cls.day = timezone.localdate() + timedelta(days=1)

    # Create a reservation through the production service with overridable test defaults.
    def book(self, **kwargs):
        data = dict(customer=self.customer, vehicle=self.vehicle, slot=self.slot, day=self.day, start=time(10), end=time(11))
        data.update(kwargs)
        return create_booking(**data)

    # Regression check: profiles are created.
    def test_profiles_are_created(self):
        self.assertEqual(self.customer.profile.role, 'USER')

    # Regression check: customer booking and adjacent booking.
    def test_customer_booking_and_adjacent_booking(self):
        self.book()
        self.book(customer=self.other, vehicle=self.vehicle2, start=time(11), end=time(12))
        self.assertEqual(Booking.objects.count(), 2)

    # Regression check: overlap rejected.
    def test_overlap_rejected(self):
        self.book()
        with self.assertRaises(ValidationError):
            self.book(customer=self.other, vehicle=self.vehicle2, start=time(10, 30))

    # Regression check: customer overlap across slots rejected.
    def test_customer_overlap_across_slots_rejected(self):
        self.book()
        with self.assertRaises(ValidationError):
            self.book(slot=self.slot2)

    # Regression check: foreign vehicle rejected.
    def test_foreign_vehicle_rejected(self):
        with self.assertRaises(ValidationError):
            self.book(vehicle=self.vehicle2)

    # Regression check: past and invalid time rejected.
    def test_past_and_invalid_time_rejected(self):
        for kwargs in [{'day': self.day-timedelta(days=2)}, {'end': time(9)}]:
            with self.assertRaises(ValidationError):
                self.book(**kwargs)

    # Regression check: future booking does not block current availability.
    def test_future_booking_does_not_block_current_availability(self):
        self.book()
        self.assertEqual(slot_statuses()[0]['status'], 'AVAILABLE')
        self.assertEqual(slot_statuses(self.day, time(10), time(11))[0]['status'], 'RESERVED')

    # Regression check: cancel releases slot and protects owner.
    def test_cancel_releases_slot_and_protects_owner(self):
        booking = self.book()
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(f'/bookings/{booking.pk}/cancel/').status_code, 404)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(f'/bookings/{booking.pk}/cancel/').status_code, 405)
        self.client.post(f'/bookings/{booking.pk}/cancel/')
        self.assertEqual(slot_statuses(self.day, time(10), time(11))[0]['status'], 'AVAILABLE')

    # Regression check: staff can book new customer vehicle.
    def test_staff_can_book_new_customer_vehicle(self):
        self.client.force_login(self.staff)
        response = self.client.post('/book/', {'customer': self.customer.username, 'vehicle_no': 'MH 01 XY 1234', 'vehicle_type': 'CAR', 'slot': self.slot.pk, 'booking_date': self.day.isoformat(), 'from_time': '10:00', 'to_time': '11:00'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.get().user, self.customer)
        self.assertEqual(Vehicle.objects.get(vehicle_no='MH01XY1234').user, self.customer)

    # Regression check: staff manual booking validates customer and vehicle owner.
    def test_staff_manual_booking_validates_customer_and_vehicle_owner(self):
        self.client.force_login(self.staff)
        data = {'customer': self.customer.username, 'vehicle_no': self.vehicle2.vehicle_no,
                'vehicle_type': 'CAR', 'slot': self.slot.pk, 'booking_date': self.day.isoformat(),
                'from_time': '10:00', 'to_time': '11:00'}
        response = self.client.post('/book/', data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Booking.objects.exists())
        for username in ['missing-customer', self.staff.username]:
            response = self.client.post('/book/', {**data, 'customer': username})
            self.assertIn('customer', response.context['form'].errors)
        self.customer.is_active = False
        self.customer.save()
        response = self.client.post('/book/', data)
        self.assertIn('customer', response.context['form'].errors)
        self.assertFalse(Booking.objects.exists())

    # Regression check: staff can type existing vehicle number.
    def test_staff_can_type_existing_vehicle_number(self):
        self.client.force_login(self.staff)
        response = self.client.post('/book/', {'customer': self.customer.username,
            'vehicle_no': 'dl 01 ab 1234', 'vehicle_type': 'CAR', 'slot': self.slot.pk,
            'booking_date': self.day.isoformat(), 'from_time': '10:00', 'to_time': '11:00'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Booking.objects.get().vehicle, self.vehicle)
        response = self.client.get('/book/', {'customer': self.customer.pk})
        self.assertEqual(response.context['form']['customer'].value(), self.customer.username)
        self.assertNotIn('vehicle', response.context['form'].fields)

    # Regression check: role access.
    def test_role_access(self):
        self.client.force_login(self.customer)
        for url in ['/people/', '/gate/', '/reports/', '/manage-parking/']:
            self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.staff)
        for url in ['/reports/', '/manage-parking/']:
            self.assertEqual(self.client.get(url).status_code, 403)

    # Regression check: all role pages render.
    def test_all_role_pages_render(self):
        self.book()
        for user in [self.customer, self.staff, self.admin]:
            self.client.force_login(user)
            pages = ['/dashboard/', '/slots/', '/book/', '/bookings/', '/vehicles/', '/penalties/']
            if user != self.customer:
                pages += ['/people/', '/gate/']
            if user == self.admin:
                pages += ['/manage-parking/', '/reports/', '/reports/pdf/']
            for url in pages:
                with self.subTest(user=user.username, url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    # Regression check: api validation and login.
    def test_api_validation_and_login(self):
        self.assertEqual(self.client.get('/api/slots/').status_code, 302)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get('/api/slots/?booking_date=wrong').status_code, 400)

    # Regression check: history is private.
    def test_history_is_private(self):
        self.book()
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get('/bookings/'), self.vehicle.vehicle_no)

    # Regression check: staff cannot create staff account.
    def test_staff_cannot_create_staff_account(self):
        self.client.force_login(self.staff)
        response = self.client.post('/people/', {'username': 'newcustomer', 'email': 'customer@example.com', 'password1': 'A-unique-secret-7648', 'password2': 'A-unique-secret-7648', 'role': 'GUARD'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.get(username='newcustomer').profile.role, 'USER')

    # Regression check: registration cannot escalate role.
    def test_registration_cannot_escalate_role(self):
        response = self.client.post('/register/', {'username': 'selfsignup', 'email': 'signup@example.com', 'password1': 'A-unique-secret-7648', 'password2': 'A-unique-secret-7648', 'role': 'ADMIN'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.get(username='selfsignup').profile.role, 'USER')

    # Regression check: gate checks booking window and prevents duplicate entry.
    def test_gate_checks_booking_window_and_prevents_duplicate_entry(self):
        from unittest.mock import patch
        current = timezone.make_aware(__import__('datetime').datetime.combine(self.day, time(10, 15)))
        self.book()
        self.client.force_login(self.staff)
        with patch('parking.views.timezone.localtime', return_value=current):
            self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'entry'})
            self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'entry'})
            self.assertEqual(EntryExitLog.objects.count(), 1)
            self.assertEqual(Booking.objects.get().status, 'ACTIVE')
            self.client.post('/gate/', {'vehicle_no': self.vehicle.vehicle_no, 'action': 'exit'})
            self.assertEqual(Booking.objects.get().status, 'COMPLETED')
            self.assertEqual(EntryExitLog.objects.get().status, 'EXITED')

    # Regression check: csrf required.
    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.customer)
        self.assertEqual(client.post('/book/', {}).status_code, 403)
        self.assertEqual(client.get('/logout/').status_code, 405)


from django.test import override_settings
from django.core import mail
from django.core.cache import cache
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from io import BytesIO
from pypdf import PdfReader

# Check private PDFs and the complete password-reset lifecycle.
@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class SlipAndRecoveryTests(TestCase):
    # Create shared test fixtures in Django's isolated test database.
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user('slipowner', email='owner@example.com', password='Old-password-9382')
        cls.outsider = User.objects.create_user('outsider', email='other@example.com', password='Old-password-9382')
        cls.staff = User.objects.create_user('slipstaff', password='Old-password-9382')
        cls.admin = User.objects.create_user('slipadmin', password='Old-password-9382')
        Profile.objects.filter(user=cls.staff).update(role='GUARD')
        Profile.objects.filter(user=cls.admin).update(role='ADMIN')
        zone = ParkingZone.objects.create(name='North & South <Zone>')
        slot = ParkingSlot.objects.create(zone=zone, slot_no='A-12')
        vehicle = Vehicle.objects.create(user=cls.owner, vehicle_no='DL01ZZ1234')
        cls.booking = Booking.objects.create(user=cls.owner, vehicle=vehicle, slot=slot,
            booking_date=timezone.localdate()+timedelta(days=1), from_time=time(10), to_time=time(12))

    # Reset per-test state so cache/mail behavior does not leak between test cases.
    def setUp(self):
        cache.clear()

    # Build a password-reset URL with Django's signed, time-limited token.
    def reset_url(self, user=None):
        user = user or self.owner
        return reverse('password_reset_confirm', kwargs={'uidb64': urlsafe_base64_encode(force_bytes(user.pk)), 'token': default_token_generator.make_token(user)})

    # Regression check: pdf contains booking fields on one page.
    def test_pdf_contains_booking_fields_on_one_page(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('booking_slip', args=[self.booking.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment;', response['Content-Disposition'])
        self.assertIn('no-store', response['Cache-Control'])
        pdf = PdfReader(BytesIO(response.content))
        self.assertEqual(len(pdf.pages), 1)
        text = pdf.pages[0].extract_text()
        for expected in ['DL01ZZ1234', 'A-12', 'North & South <Zone>', '10:00 AM IST', '12:00 PM IST', 'BOOKED', 'not a payment receipt']:
            self.assertIn(expected, text)

    # Regression check: slip and detail are private.
    def test_slip_and_detail_are_private(self):
        for route in ['booking_slip', 'booking_detail']:
            url = reverse(route, args=[self.booking.pk])
            self.client.logout()
            self.assertEqual(self.client.get(url).status_code, 302)
            self.client.force_login(self.outsider)
            self.assertEqual(self.client.get(url).status_code, 404)
            for user in [self.owner, self.staff, self.admin]:
                self.client.force_login(user)
                self.assertEqual(self.client.get(url).status_code, 200)

    # Regression check: cancelled pdf is not valid for entry.
    def test_cancelled_pdf_is_not_valid_for_entry(self):
        self.booking.status = 'CANCELLED'
        self.booking.save()
        self.client.force_login(self.owner)
        response = self.client.get(reverse('booking_slip', args=[self.booking.pk]))
        text = ''.join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn('CANCELLED BOOKING', text)
        self.assertIn('not valid for parking entry', text)

    # Regression check: download link on history and detail.
    def test_download_link_on_history_and_detail(self):
        self.client.force_login(self.owner)
        url = reverse('booking_slip', args=[self.booking.pk])
        self.assertContains(self.client.get('/bookings/'), url)
        self.assertContains(self.client.get(reverse('booking_detail', args=[self.booking.pk])), url)

    # Regression check: password reset email and account privacy.
    def test_password_reset_email_and_account_privacy(self):
        response = self.client.post('/forgot-password/', {'email': 'owner@example.com'})
        self.assertRedirects(response, '/forgot-password/sent/')
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('/reset-password/', mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ['owner@example.com'])
        unknown = self.client.post('/forgot-password/', {'email': 'unknown@example.com'})
        self.assertEqual(response.status_code, unknown.status_code)
        self.assertEqual(response.url, unknown.url)
        self.assertEqual(len(mail.outbox), 1)

    # Regression check: reset link changes password and cannot be reused.
    def test_reset_link_changes_password_and_cannot_be_reused(self):
        url = self.reset_url()
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        password = 'Fresh-Secret-92561'
        result = self.client.post(response.url, {'new_password1': password, 'new_password2': password})
        self.assertRedirects(result, '/reset-password/complete/')
        self.assertTrue(self.client.login(username=self.owner.username, password=password))
        self.owner.refresh_from_db()
        self.assertFalse(self.owner.check_password('Old-password-9382'))
        self.client.logout()
        self.assertContains(self.client.get(url), 'This link has')

    # Regression check: expired link and bad token are rejected.
    def test_expired_link_and_bad_token_are_rejected(self):
        from unittest.mock import patch
        url = self.reset_url()
        future = default_token_generator._now()+timedelta(hours=2)
        with patch.object(default_token_generator, '_now', return_value=future):
            self.assertContains(self.client.get(url), 'This link has')
        self.assertContains(self.client.get('/reset-password/invalid/invalid-token/'), 'This link has')

    # Regression check: weak password is rejected.
    def test_weak_password_is_rejected(self):
        url = self.client.get(self.reset_url()).url
        response = self.client.post(url, {'new_password1': '123', 'new_password2': '123'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'too short')
        self.owner.refresh_from_db()
        self.assertTrue(self.owner.check_password('Old-password-9382'))

    # Regression check: reset requests are throttled.
    def test_reset_requests_are_throttled(self):
        for _ in range(3):
            self.client.post('/forgot-password/', {'email': 'owner@example.com'})
        self.assertEqual(len(mail.outbox), 1)

    # Regression check: inactive account receives no reset.
    def test_inactive_account_receives_no_reset(self):
        self.owner.is_active = False
        self.owner.save()
        self.client.post('/forgot-password/', {'email': 'owner@example.com'})
        self.assertEqual(len(mail.outbox), 0)

    # Regression check: email failure does not crash or expose account.
    def test_email_failure_does_not_crash_or_expose_account(self):
        from unittest.mock import patch
        from smtplib import SMTPException
        with patch('parking.auth_views.PasswordResetView.form_valid', side_effect=SMTPException('unavailable')):
            self.assertRedirects(self.client.post('/forgot-password/', {'email': 'owner@example.com'}), '/forgot-password/sent/')

    # Regression check: authentication screens render and use local styles.
    def test_authentication_screens_render_and_use_local_styles(self):
        for url in ['/login/', '/admin-login/', '/register/', '/forgot-password/', '/forgot-password/sent/', '/reset-password/complete/']:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, '/static/vendor/bootstrap.min.css')
                self.assertNotContains(response, 'cdn.jsdelivr.net')
        self.assertContains(self.client.get('/admin-login/'), 'Sign in as administrator')

    # Regression check: forgot password requires csrf.
    def test_forgot_password_requires_csrf(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post('/forgot-password/', {'email': 'owner@example.com'}).status_code, 403)


# Check role dashboard data, owner privacy, counts and empty states.
class RoleDashboardTests(TestCase):
    # Create shared test fixtures in Django's isolated test database.
    @classmethod
    def setUpTestData(cls):
        from datetime import datetime
        cls.now = timezone.make_aware(datetime(2026, 9, 23, 12, 0))
        cls.customer = User.objects.create_user('dashcustomer', first_name='Aarav')
        cls.other = User.objects.create_user('privatecustomer', first_name='Private Customer')
        cls.staff = User.objects.create_user('dashstaff')
        cls.staff.profile.role = 'GUARD'
        cls.staff.profile.save()
        cls.admin = User.objects.create_superuser('dashadmin', email='admin@example.com', password='Test-password-9123')
        zone = ParkingZone.objects.create(name='Dashboard zone')
        cls.slots = [ParkingSlot.objects.create(zone=zone, slot_no=f'A-{i}') for i in range(4)]
        cls.vehicle = Vehicle.objects.create(user=cls.customer, vehicle_no='MYCAR123')
        cls.other_vehicle = Vehicle.objects.create(user=cls.other, vehicle_no='PRIVATECAR999')
        cls.next_booking = Booking.objects.create(user=cls.customer, vehicle=cls.vehicle, slot=cls.slots[0], booking_date=cls.now.date()+timedelta(days=1), from_time=time(10), to_time=time(11))
        cls.completed = Booking.objects.create(user=cls.customer, vehicle=cls.vehicle, slot=cls.slots[0], booking_date=cls.now.date()-timedelta(days=1), from_time=time(10), to_time=time(11), status='COMPLETED')
        cls.active = Booking.objects.create(user=cls.other, vehicle=cls.other_vehicle, slot=cls.slots[1], booking_date=cls.now.date(), from_time=time(8), to_time=time(9), status='ACTIVE')
        cls.expired = Booking.objects.create(user=cls.other, vehicle=cls.other_vehicle, slot=cls.slots[2], booking_date=cls.now.date(), from_time=time(9), to_time=time(10))
        cls.expected = Booking.objects.create(user=cls.other, vehicle=cls.other_vehicle, slot=cls.slots[3], booking_date=cls.now.date(), from_time=time(14), to_time=time(15))

    # Request a role dashboard with a fixed local time for deterministic assertions.
    def dashboard_for(self, user):
        from unittest.mock import patch
        self.client.force_login(user)
        with patch('parking.dashboard.timezone.localtime', return_value=self.now):
            return self.client.get('/dashboard/')

    # Regression check: admin counts chart and role sections.
    def test_admin_counts_chart_and_role_sections(self):
        response = self.dashboard_for(self.admin)
        self.assertContains(response, 'Booking activity')
        self.assertContains(response, 'Space utilisation')
        self.assertEqual(response.context['week_total'], 4)
        self.assertEqual(len(response.context['week']), 7)
        self.assertEqual(response.context['week'][-1]['value'], 3)
        self.assertEqual(response.context['available'], 3)
        self.assertEqual(response.context['occupied'], 1)
        self.assertEqual(response.context['allocation_percent'], 25)
        self.assertEqual(response.context['users_count'], 2)  # Superusers are not customers.

    # Regression check: customer data remains private and next booking is correct.
    def test_customer_data_remains_private_and_next_booking_is_correct(self):
        response = self.dashboard_for(self.customer)
        self.assertContains(response, 'Find my parking')
        self.assertContains(response, 'Download slip')
        self.assertNotContains(response, 'PRIVATECAR999')
        self.assertNotContains(response, 'Private Customer')
        self.assertNotContains(response, 'Booking activity')
        self.assertNotContains(response, 'Gate operations')
        self.assertEqual(response.context['next_booking'], self.next_booking)
        self.assertEqual(response.context['upcoming_count'], 1)
        self.assertEqual(response.context['my_completed'], 1)

    # Regression check: staff queue excludes expired and future day reservations.
    def test_staff_queue_excludes_expired_and_future_day_reservations(self):
        response = self.dashboard_for(self.staff)
        self.assertContains(response, 'Arrival queue')
        self.assertContains(response, 'Check in vehicle')
        self.assertNotContains(response, 'Reports &amp; insights')
        self.assertEqual(response.context['expected_today'], 1)
        self.assertEqual([b.pk for b in response.context['arrival_queue']], [self.active.pk, self.expected.pk])

    # Regression check: active booking takes priority on customer dashboard.
    def test_active_booking_takes_priority_on_customer_dashboard(self):
        self.completed.status = 'ACTIVE'
        self.completed.save()
        response = self.dashboard_for(self.customer)
        self.assertEqual(response.context['next_booking'], self.completed)
        self.assertContains(response, "You're parked.")

    # Regression check: customer empty upcoming state.
    def test_customer_empty_upcoming_state(self):
        self.next_booking.status = 'CANCELLED'
        self.next_booking.save()
        response = self.dashboard_for(self.customer)
        self.assertIsNone(response.context['next_booking'])
        self.assertContains(response, 'Your next space is waiting.')
        self.assertNotContains(response, 'Download slip')

    # Regression check: dashboard search prefills booking form.
    def test_dashboard_search_prefills_booking_form(self):
        self.client.force_login(self.customer)
        response = self.client.get('/book/', {'booking_date': '2026-10-24', 'from_time': '13:00', 'to_time': '15:00'})
        self.assertEqual(response.context['form'].initial['booking_date'], '2026-10-24')
        self.assertEqual(response.context['form'].initial['from_time'], '13:00')
        self.assertEqual(response.context['form'].initial['to_time'], '15:00')

    # Regression check: admin empty parking layout.
    def test_admin_empty_parking_layout(self):
        Booking.objects.all().delete()
        ParkingSlot.objects.all().delete()
        ParkingZone.objects.all().delete()
        response = self.dashboard_for(self.admin)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['allocation_percent'], 0)
        self.assertEqual(response.context['week_total'], 0)
        self.assertContains(response, 'No parking zones yet')
