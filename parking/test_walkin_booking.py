from datetime import time, timedelta, datetime
from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.utils import timezone
from .models import Booking, Vehicle, ParkingZone, ParkingSlot, Penalty, EntryExitLog
from .services import slot_statuses

class WalkInAndDeleteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff=User.objects.create_user('deskstaff')
        cls.staff.profile.role='GUARD';cls.staff.profile.save()
        cls.admin=User.objects.create_user('deskadmin')
        cls.admin.profile.role='ADMIN';cls.admin.profile.save()
        cls.customer=User.objects.create_user('registered',first_name='Existing',last_name='Customer')
        zone=ParkingZone.objects.create(name='Visitor zone')
        cls.slot=ParkingSlot.objects.create(zone=zone,slot_no='01')
        cls.slot2=ParkingSlot.objects.create(zone=zone,slot_no='02')
        cls.day=timezone.localdate()+timedelta(days=1)

    def book(self, **changes):
        data={'customer':'Ravi Kumar','vehicle_no':'DL 01 NEW 123','vehicle_type':'CAR',
              'slot':self.slot.pk,'booking_date':self.day.isoformat(),'from_time':'10:00','to_time':'11:00'}
        data.update(changes)
        return self.client.post('/book/',data)

    def test_walkin_name_books_without_a_login_and_works_at_gate(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.book().status_code,302)
        b=Booking.objects.get()
        self.assertEqual(b.user.get_full_name(),'Ravi Kumar')
        self.assertFalse(b.user.has_usable_password())
        self.assertTrue(b.user.is_active)
        self.assertEqual(b.user.profile.role,'USER')
        self.assertEqual(b.vehicle.user,b.user)
        self.assertContains(self.client.get('/bookings/',{'q':'Ravi Kumar'}),'Ravi Kumar')
        with patch('parking.views.timezone.localtime',return_value=timezone.make_aware(datetime.combine(self.day,time(10,15)))):
            self.client.post('/gate/',{'vehicle_no':b.vehicle.vehicle_no,'action':'entry'})
        b.refresh_from_db();self.assertEqual(b.status,'ACTIVE')
        self.assertTrue(EntryExitLog.objects.filter(booking=b,status='INSIDE').exists())

    def test_admin_can_book_walkin_and_reuse_owner_for_same_vehicle(self):
        self.client.force_login(self.admin);self.book()
        b=Booking.objects.get();count=User.objects.count()
        self.assertEqual(self.book(customer='  ravi   kumar ',from_time='11:00',to_time='12:00').status_code,302)
        self.assertEqual(User.objects.count(),count)
        self.assertEqual(set(Booking.objects.values_list('user_id',flat=True)),{b.user_id})
        self.assertEqual(self.client.get('/book/',{'customer':b.user_id}).context['form']['customer'].value(),'Ravi Kumar')

    def test_same_name_on_a_different_vehicle_is_not_identity_proof(self):
        self.client.force_login(self.staff);self.book()
        self.assertEqual(self.book(vehicle_no='NEW456',slot=self.slot2.pk).status_code,302)
        self.assertEqual(Booking.objects.values('user_id').distinct().count(),2)

    def test_existing_vehicle_full_name_works_but_other_name_does_not(self):
        v=Vehicle.objects.create(user=self.customer,vehicle_no='EXIST123')
        self.client.force_login(self.staff)
        bad=self.book(vehicle_no=v.vehicle_no)
        self.assertIn('customer',bad.context['form'].errors)
        self.assertFalse(Booking.objects.exists())
        self.assertEqual(self.book(customer='Existing Customer',vehicle_no=v.vehicle_no).status_code,302)
        self.assertEqual(Booking.objects.get().user,self.customer)

    def test_failed_booking_rolls_back_walkin_owner_vehicle_and_profile(self):
        self.client.force_login(self.staff);self.book()
        users=User.objects.count();vehicles=Vehicle.objects.count()
        response=self.book(customer='Another Visitor',vehicle_no='DIFFERENT123')
        self.assertEqual(response.status_code,200)
        self.assertEqual(User.objects.count(),users);self.assertEqual(Vehicle.objects.count(),vehicles)
        self.assertEqual(Booking.objects.count(),1)

    def test_customer_cannot_use_staff_fields_to_create_a_walkin(self):
        self.client.force_login(self.customer)
        users=User.objects.count();self.assertEqual(self.book().status_code,200)
        self.assertFalse(Booking.objects.exists());self.assertEqual(User.objects.count(),users)

    def test_delete_releases_slot_and_preserves_gate_and_penalty_records(self):
        self.client.force_login(self.staff);self.book();b=Booking.objects.get()
        penalty=Penalty.objects.create(booking=b,vehicle=None,reason='Keep this fine',amount=50)
        log=EntryExitLog.objects.create(booking=b,vehicle=b.vehicle,status='EXITED')
        vehicle_id=b.vehicle_id;owner=b.user
        response=self.client.post(f'/bookings/{b.pk}/delete/')
        self.assertEqual(response.status_code,302);self.assertFalse(Booking.objects.exists())
        self.assertTrue(Vehicle.objects.filter(pk=vehicle_id).exists())
        penalty.refresh_from_db();log.refresh_from_db()
        self.assertIsNone(penalty.booking_id);self.assertEqual(penalty.vehicle_id,vehicle_id);self.assertIsNone(log.booking_id)
        self.assertEqual(slot_statuses(self.day,time(10),time(11))[0]['status'],'AVAILABLE')
        self.client.force_login(owner);self.assertContains(self.client.get('/penalties/'),'Keep this fine')

    def test_delete_requires_staff_post_and_csrf(self):
        self.client.force_login(self.staff);self.book();b=Booking.objects.get();url=f'/bookings/{b.pk}/delete/'
        self.assertEqual(self.client.get(url).status_code,405)
        csrf=Client(enforce_csrf_checks=True);csrf.force_login(self.admin)
        self.assertEqual(csrf.post(url).status_code,403)
        self.client.force_login(b.user);self.assertEqual(self.client.post(url).status_code,403)
        self.assertNotContains(self.client.get('/bookings/'),'aria-label="Delete booking')
        self.client.force_login(self.admin);self.assertEqual(self.client.post(url).status_code,302)
        self.assertEqual(self.client.post(url).status_code,404)

    def test_active_or_inside_booking_cannot_be_deleted(self):
        self.client.force_login(self.staff);self.book();b=Booking.objects.get();url=f'/bookings/{b.pk}/delete/'
        b.status='ACTIVE';b.save();self.client.post(url);self.assertTrue(Booking.objects.filter(pk=b.pk).exists())
        b.status='BOOKED';b.save();EntryExitLog.objects.create(booking=b,vehicle=b.vehicle,status='INSIDE')
        self.client.post(url);self.assertTrue(Booking.objects.filter(pk=b.pk).exists())
