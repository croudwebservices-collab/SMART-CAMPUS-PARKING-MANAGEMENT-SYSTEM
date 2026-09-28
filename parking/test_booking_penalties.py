from datetime import datetime, time, timedelta
from decimal import Decimal
from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.utils import timezone
from .models import Vehicle, ParkingZone, ParkingSlot, Booking, Penalty


class BookingAndPenaltyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.customer = User.objects.create_user('penaltycustomer')
        cls.other = User.objects.create_user('penaltyother')
        cls.staff = User.objects.create_user('penaltystaff')
        cls.staff.profile.role = 'GUARD'
        cls.staff.profile.save()
        cls.admin = User.objects.create_user('penaltyadmin')
        cls.admin.profile.role = 'ADMIN'
        cls.admin.profile.save()
        cls.vehicle = Vehicle.objects.create(user=cls.customer, vehicle_no='TEST123')
        cls.other_vehicle = Vehicle.objects.create(user=cls.other, vehicle_no='OTHER123')
        zone = ParkingZone.objects.create(name='Penalty test')
        cls.slot = ParkingSlot.objects.create(zone=zone, slot_no='01')
        cls.booking = Booking.objects.create(user=cls.customer, vehicle=cls.vehicle, slot=cls.slot,
            booking_date=timezone.localdate()+timedelta(days=1), from_time=time(10), to_time=time(11))

    def issue(self, **changes):
        data = {'action': 'create', 'vehicle_no': 'test 123', 'reason': 'Wrong zone', 'amount': '200.00'}
        data.update(changes)
        return self.client.post('/penalties/', data)

    def test_admin_and_staff_create_customer_visible_penalties(self):
        for actor in (self.admin, self.staff):
            with self.subTest(actor=actor.username):
                self.client.force_login(actor)
                self.assertEqual(self.issue(booking_reference=f'PE-{self.booking.pk:06d}').status_code,302)
                response = self.client.get('/penalties/')
                self.assertContains(response, 'Wrong zone')
                self.assertContains(response, self.customer.username)
        self.client.force_login(self.customer)
        response=self.client.get('/penalties/')
        self.assertEqual(len(response.context['penalties']),2)
        self.assertNotContains(response,'id="penalty-form"')
        self.assertNotContains(response,'Mark paid')
        self.client.force_login(self.other)
        self.assertFalse(self.client.get('/penalties/').context['penalties'].exists())

    def test_penalty_without_booking_renders_for_all_roles(self):
        Penalty.objects.create(vehicle=self.vehicle, reason='No booking violation', amount=50)
        for actor in (self.admin,self.staff,self.customer):
            self.client.force_login(actor)
            self.assertContains(self.client.get('/penalties/'),'No booking violation')

    def test_customer_cannot_create_or_mark_paid(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.issue().status_code,403)
        self.assertFalse(Penalty.objects.exists())
        item=Penalty.objects.create(vehicle=self.vehicle,reason='Pending fine',amount=50)
        self.assertEqual(self.client.post('/penalties/',{'action':'mark_paid','penalty_id':item.pk}).status_code,403)
        item.refresh_from_db(); self.assertEqual(item.status,'PENDING')

    def test_only_admin_can_record_payment_and_repeated_request_is_safe(self):
        item=Penalty.objects.create(vehicle=self.vehicle,reason='Fine',amount=50)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post('/penalties/',{'action':'mark_paid','penalty_id':item.pk}).status_code,403)
        self.client.force_login(self.admin)
        for _ in range(2): self.assertEqual(self.client.post('/penalties/',{'action':'mark_paid','penalty_id':item.pk}).status_code,302)
        item.refresh_from_db(); self.assertEqual(item.status,'PAID')
        self.assertEqual(Penalty.objects.count(),1)

    def test_invalid_and_mismatched_penalties_do_not_save(self):
        self.client.force_login(self.staff)
        for changes in [{'amount':'-1'}, {'amount':'0'}, {'amount':'NaN'}, {'amount':'100000000'}, {'reason':''}, {'vehicle_no':'UNKNOWN'}, {'booking_reference':'bogus'}, {'vehicle_no':self.other_vehicle.vehicle_no,'booking_reference':str(self.booking.pk)}]:
            with self.subTest(changes=changes):
                response=self.issue(**changes)
                self.assertEqual(response.status_code,200)
                self.assertTrue(response.context['penalty_form'].errors)
                self.assertFalse(Penalty.objects.exists())
        self.assertEqual(self.issue(amount='0.01').status_code,302)
        self.assertEqual(Penalty.objects.get().amount,Decimal('0.01'))

    def test_penalty_posts_require_csrf(self):
        client=Client(enforce_csrf_checks=True); client.force_login(self.admin)
        self.assertEqual(client.post('/penalties/',{'action':'create'}).status_code,403)

    def test_invalid_action_and_identifier(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post('/penalties/',{'action':'unexpected'}).status_code,400)
        self.assertEqual(self.client.post('/penalties/',{'action':'mark_paid','penalty_id':'x'}).status_code,400)

    def test_all_roles_get_future_same_day_default_window(self):
        for hour, minute in [(9,0),(23,0),(23,55)]:
            now=timezone.make_aware(datetime.combine(timezone.localdate(),time(hour,minute)))
            for actor in (self.customer,self.staff,self.admin):
                self.client.force_login(actor)
                with patch('parking.views.timezone.localtime',return_value=now):
                    form=self.client.get('/book/').context['form']
                start=datetime.combine(form.initial['booking_date'],time.fromisoformat(form.initial['from_time']))
                end=datetime.combine(form.initial['booking_date'],time.fromisoformat(form.initial['to_time']))
                self.assertGreater(timezone.make_aware(start),now)
                self.assertEqual(end-start,timedelta(hours=1))
                self.assertEqual(list(form.fields)[-1],'slot')
                self.assertIn('form-select',form.fields['slot'].widget.attrs['class'])

    def test_empty_post_does_not_restore_valid_defaults(self):
        self.client.force_login(self.customer)
        response=self.client.post('/book/',{})
        self.assertTrue(response.context['form'].is_bound)
        self.assertIn('booking_date',response.context['form'].errors)
