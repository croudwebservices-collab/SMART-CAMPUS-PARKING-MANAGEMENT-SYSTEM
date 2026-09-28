# PURPOSE: End-to-end Chrome checks with temporary sample data; screenshots/PDFs are saved locally and the real database is not modified.
"""Exercise Smart Campus Parking Management System in Chrome using an isolated temporary database.
Run: .venv\\Scripts\\python.exe scripts/verify_ui.py
Requires requirements-dev.txt and a locally installed Chrome browser.
"""
import os
import re
import sys
import tempfile
import threading
from datetime import timedelta, time
from pathlib import Path
from wsgiref.simple_server import make_server, WSGIRequestHandler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'parking_project.settings')
preview_dir = ROOT / '.artifacts' / 'ui'
preview_dir.mkdir(parents=True, exist_ok=True)

with tempfile.TemporaryDirectory(prefix='smart-campus-parking-ui-') as temp:
    from django.conf import settings
    settings.DATABASES['default']['NAME'] = str(Path(temp) / 'preview.sqlite3')
    settings.EMAIL_BACKEND = 'django.core.mail.backends.locmem.EmailBackend'
    settings.ALLOWED_HOSTS = ['127.0.0.1', 'localhost']
    import django
    django.setup()
    from django.core.management import call_command
    from django.contrib.auth.models import User
    from django.contrib.staticfiles.handlers import StaticFilesHandler
    from django.core.wsgi import get_wsgi_application
    from django.core import mail
    from django.db import connections
    from django.utils import timezone
    from parking.models import ParkingZone, ParkingSlot, Vehicle, Booking, EntryExitLog
    call_command('migrate', verbosity=0)
    password = 'Preview-only-Password-6284'
    customer = User.objects.create_user('previewcustomer', email='preview@example.com', password=password, first_name='Aarav', last_name='Sharma')
    admin = User.objects.create_superuser('previewadmin', email='admin@example.com', password=password, first_name='Mohit')
    staff = User.objects.create_user('previewstaff', password=password, first_name='Riya')
    staff.profile.role = 'GUARD'
    staff.profile.save()
    for name in ['North Wing', 'South Wing']:
        zone = ParkingZone.objects.create(name=name, zone_type='Covered parking')
        for index in range(1, 13):
            ParkingSlot.objects.create(zone=zone, slot_no=f'{name[0]}-{index:02}')
    vehicle = Vehicle.objects.create(user=customer, vehicle_no='DL01AB1234', model='Honda City')
    next_day = timezone.localdate()+timedelta(days=1)
    booking = Booking.objects.create(user=customer, vehicle=vehicle, slot=ParkingSlot.objects.first(), booking_date=next_day, from_time=time(10), to_time=time(12))
    # Representative preview data, confined to this temporary database.
    preview_now = timezone.localtime()
    preview_slots = list(ParkingSlot.objects.order_by('pk'))
    preview_owners = []
    preview_vehicles = []
    for index, name in enumerate(['Neha Kapoor', 'Rahul Mehta', 'Priya Shah', 'Arjun Rao', 'Ananya Patel', 'Rohan Singh', 'Isha Verma']):
        first, last = name.split(' ', 1)
        owner = User.objects.create(username=f'previewguest{index}', first_name=first, last_name=last, password='!')
        preview_owners.append(owner)
        preview_vehicles.append(Vehicle.objects.create(user=owner, vehicle_no=f'MH02AB{3100+index}'))
    for index, status in enumerate(['ACTIVE']*4+['BOOKED']*3):
        reservation = Booking.objects.create(user=preview_owners[index], vehicle=preview_vehicles[index], slot=preview_slots[index+1], booking_date=preview_now.date(), from_time=time(0), to_time=time(23,59), status=status)
        if status == 'ACTIVE':
            EntryExitLog.objects.create(vehicle=preview_vehicles[index], booking=reservation, guard=staff, entry_time=preview_now-timedelta(minutes=(index+1)*17), status='INSIDE')
    for day_offset, amount in enumerate([2,5,3,6,4,5], start=1):
        for index in range(amount):
            Booking.objects.create(user=preview_owners[index], vehicle=preview_vehicles[index], slot=preview_slots[index+1], booking_date=preview_now.date()-timedelta(days=day_offset), from_time=time(9), to_time=time(11), status='COMPLETED')
    for day_offset in [2,4]:
        Booking.objects.create(user=customer, vehicle=vehicle, slot=preview_slots[0], booking_date=preview_now.date()-timedelta(days=day_offset), from_time=time(10), to_time=time(12), status='COMPLETED')
    # Local browser-test HTTP handler that suppresses noisy access logs.
    class QuietHandler(WSGIRequestHandler):
        # Suppress routine local HTTP access logs during browser verification.
        def log_message(self, *args):
            pass
    server = make_server('127.0.0.1', 0, StaticFilesHandler(get_wsgi_application()), handler_class=QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    from playwright.sync_api import sync_playwright, expect
    browser_errors = []
    checks = []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel='chrome', headless=True)
            context = browser.new_context(viewport={'width':1440, 'height':1000}, device_scale_factor=1)
            page = context.new_page()
            page.on('pageerror', lambda error: browser_errors.append(str(error)))
            # Open a local test page and require an HTTP 200 response.
            def visit(path):
                response = page.goto(base+path, wait_until='networkidle')
                assert response.status == 200, (path, response.status)
            # Save a browser screenshot and fail if the page overflows horizontally.
            def capture(name):
                page.screenshot(path=str(preview_dir/name), full_page=True)
                assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), 'Horizontal overflow: '+name
                # A visible sidebar must contain its links below the brand, not off-screen to the right.
                if page.viewport_size['width'] >= 992 and page.locator('#workspaceSidebar').count():
                    sidebar = page.locator('#workspaceSidebar').bounding_box()
                    brand = page.locator('.sidebar-brand').bounding_box()
                    link = page.locator('.sidebar-nav a').first.bounding_box()
                    assert link['y'] >= brand['y'] + brand['height'], 'Sidebar menu is beside brand: '+name
                    assert sidebar['x'] <= link['x'] and link['x'] + link['width'] <= sidebar['x'] + sidebar['width'], 'Sidebar link outside panel: '+name
                    assert page.locator('.sidebar-body').evaluate('el => el.scrollWidth <= el.clientWidth'), 'Sidebar horizontal overflow: '+name
            visit('/login/')
            expect(page.get_by_role('heading', name='Welcome back.')).to_be_visible()
            capture('login-desktop.png')
            page.locator('#password').fill(password)
            page.get_by_role('button', name='Show password').click()
            expect(page.locator('#password')).to_have_attribute('type', 'text')
            page.get_by_role('button', name='Hide password').click()
            expect(page.locator('#password')).to_have_attribute('type', 'password')
            page.get_by_role('link', name='Forgot password?').click()
            capture('forgot-password-desktop.png')
            page.locator('#id_email').fill('preview@example.com')
            page.get_by_role('button', name='Send reset link').click()
            expect(page.get_by_role('heading', name='Check your inbox.')).to_be_visible()
            assert len(mail.outbox) == 1
            reset_link = re.search(r'http://[^\s]+/reset-password/[^\s]+', mail.outbox[0].body).group()
            page.goto(reset_link, wait_until='networkidle')
            new_password = 'Updated-Preview-Password-9352'
            page.locator('#id_new_password1').fill(new_password)
            page.locator('#id_new_password2').fill(new_password)
            page.get_by_role('button', name='Save new password').click()
            expect(page.get_by_role('heading', name='New password. Same easy parking.')).to_be_visible()
            checks.append('Forgot password email link, reset form and completion work in browser')
            visit('/login/')
            page.locator('#username').fill('previewcustomer')
            page.locator('#password').fill(new_password)
            page.get_by_role('button', name='Sign in', exact=True).click()
            expect(page).to_have_url(base+'/dashboard/')
            capture('customer-dashboard-desktop.png')
            page.set_viewport_size({'width':390,'height':844})
            capture('customer-dashboard-mobile.png')
            page.set_viewport_size({'width':900,'height':1000})
            capture('customer-dashboard-tablet.png')
            page.set_viewport_size({'width':1440,'height':1000})
            page.locator('#search-date').fill(next_day.isoformat())
            page.locator('#search-from').fill('15:00')
            page.locator('#search-to').fill('16:00')
            page.get_by_role('button', name='Find my parking').click()
            expect(page.locator('#id_booking_date')).to_have_value(next_day.isoformat())
            expect(page.locator('#id_from_time')).to_have_value('15:00')
            expect(page.locator('#id_to_time')).to_have_value('16:00')
            checks.append('Customer dashboard parking search carries date and times into booking form')
            visit('/bookings/')
            page.get_by_role('link', name=f'#PE-{booking.pk:06d}').click()
            capture('booking-slip-desktop.png')
            with page.expect_download() as download:
                page.get_by_role('link', name='Download PDF slip').click()
            download.value.save_as(preview_dir/'sample-booking-slip.pdf')
            checks.append('Customer login with updated password and PDF download work')
            visit('/book/')
            expect(page.locator('#id_slot')).to_be_enabled()
            slot_value = page.locator('#id_slot option').nth(1).get_attribute('value')
            page.locator('#id_slot').select_option(slot_value)
            expect(page.locator('#id_slot')).to_have_value(slot_value)
            page.locator('#id_booking_date').fill(next_day.isoformat())
            page.locator('#id_from_time').fill('13:00')
            page.locator('#id_to_time').fill('14:00')
            page.locator('#id_to_time').press('Tab')
            expect(page.locator('#availability-message')).to_contain_text('20 spaces available')
            page.locator('#id_vehicle').select_option(str(vehicle.pk))
            page.locator('#booking-slots button').first.click()
            page.get_by_role('button', name='Confirm booking').click()
            expect(page.get_by_role('heading', name='Your space is reserved.')).to_be_visible()
            checks.append('Date/time availability, slot selection and booking confirmation work')
            page.get_by_role('button', name='Log out').click()
            visit('/admin-login/')
            capture('admin-login-desktop.png')
            page.locator('#username').fill('previewadmin')
            page.locator('#password').fill(password)
            page.get_by_role('button', name='Sign in as administrator').click()
            capture('admin-dashboard-desktop.png')
            for width in [992, 1920]:
                page.set_viewport_size({'width':width,'height':1000})
                capture(f'admin-dashboard-{width}.png')
            page.set_viewport_size({'width':1440,'height':1000})
            expect(page.get_by_role('heading', name='Booking activity')).to_be_visible()
            page.set_viewport_size({'width':390,'height':844})
            capture('admin-dashboard-mobile.png')
            page.set_viewport_size({'width':900,'height':1000})
            capture('admin-dashboard-tablet.png')
            page.set_viewport_size({'width':1440,'height':1000})
            visit('/bookings/')
            capture('bookings-desktop.png')
            visit('/book/')
            expect(page.locator('#id_slot')).to_be_enabled()
            page.locator('#id_slot').select_option(index=1)
            visit('/penalties/')
            page.locator('#id_vehicle_no').fill(vehicle.vehicle_no)
            page.locator('#id_reason').fill('Admin browser penalty')
            page.locator('#id_amount').fill('200')
            page.get_by_role('button', name='Add penalty', exact=True).click()
            admin_row = page.locator('tr').filter(has_text='Admin browser penalty')
            expect(admin_row).to_contain_text('Pending')
            admin_row.get_by_role('button', name='Mark paid').click()
            expect(page.locator('tr').filter(has_text='Admin browser penalty')).to_contain_text('Paid')
            checks.append('Admin slot dropdown opens with defaults; penalty creation and payment recording work')
            # Exercise every administrator management screen at desktop and mobile widths.
            for route in ['slots', 'people', 'manage-parking', 'reports', 'penalties', 'vehicles']:
                visit('/'+route+'/')
                capture(route+'-desktop.png')
                page.set_viewport_size({'width':390,'height':844})
                capture(route+'-mobile.png')
                page.set_viewport_size({'width':1440,'height':1000})
            checks.append('Admin management pages fit desktop/mobile; sidebar links stay inside panel at 992/1440/1920px')
            page.get_by_role('button', name='Log out').click()
            visit('/login/')
            page.locator('#username').fill('previewstaff')
            page.locator('#password').fill(password)
            page.get_by_role('button', name='Sign in', exact=True).click()
            expect(page.get_by_role('heading', name="Let's keep things moving.")).to_be_visible()
            capture('staff-dashboard-desktop.png')
            page.set_viewport_size({'width':390,'height':844})
            capture('staff-dashboard-mobile.png')
            page.set_viewport_size({'width':900,'height':1000})
            capture('staff-dashboard-tablet.png')
            page.set_viewport_size({'width':1440,'height':1000})
            page.locator('#dashboard-vehicle').fill(preview_vehicles[0].vehicle_no)
            page.get_by_role('button', name='Check out vehicle').click()
            expect(page.get_by_role('status')).to_contain_text('Check-out complete')
            checks.append('Staff dashboard check-out form updates gate status successfully')
            # Staff manual entry must retain typed text and create a reservation without selectors.
            visit('/book/')
            expect(page.locator('#id_slot')).to_be_enabled()
            slot_value = page.locator('#id_slot option').nth(1).get_attribute('value')
            page.locator('#id_slot').select_option(slot_value)
            expect(page.locator('#id_slot')).to_have_value(slot_value)
            expect(page.locator('select#id_customer, select#id_vehicle')).to_have_count(0)
            page.locator('#id_customer').fill('previewcustomer')
            page.locator('#id_vehicle_no').fill(vehicle.vehicle_no)
            expect(page.locator('#id_customer')).to_have_value('previewcustomer')
            page.locator('#id_booking_date').fill(next_day.isoformat())
            page.locator('#id_from_time').fill('16:00')
            page.locator('#id_to_time').fill('17:00')
            page.locator('#id_to_time').press('Tab')
            expect(page.locator('#availability-message')).to_contain_text('spaces available')
            page.locator('#booking-slots button:not([disabled])').first.click()
            capture('staff-booking-desktop.png')
            page.set_viewport_size({'width':390,'height':844})
            capture('staff-booking-mobile.png')
            page.get_by_role('button', name='Confirm booking').click()
            expect(page.get_by_role('heading', name='Your space is reserved.')).to_be_visible()
            checks.append('Staff booking accepts typed customer/vehicle and confirms successfully on mobile')
            visit('/book/')
            page.locator('#id_customer').fill('Walk-in Demo Visitor')
            page.locator('#id_vehicle_no').fill('DL01WALK2026')
            page.locator('#id_booking_date').fill(next_day.isoformat())
            page.locator('#id_from_time').fill('18:00')
            page.locator('#id_to_time').fill('19:00')
            page.locator('#id_to_time').press('Tab')
            expect(page.locator('#id_slot')).to_be_enabled()
            page.locator('#id_slot').select_option(index=1)
            page.get_by_role('button', name='Confirm booking').click()
            expect(page.get_by_role('heading', name='Your space is reserved.')).to_be_visible()
            expect(page.locator('.ticket-details')).to_contain_text('Walk-in Demo Visitor')
            visitor_booking = int(re.search(r'/bookings/(\d+)/', page.url).group(1))
            capture('walkin-booking-mobile.png')
            visit('/bookings/')
            page.locator('.filter-bar input[name="q"]').fill('Walk-in Demo Visitor')
            page.get_by_role('button', name='Filter', exact=True).click()
            delete = page.get_by_role('button', name=f'Delete booking {visitor_booking}', exact=True)
            expect(delete).to_be_visible()
            page.once('dialog', lambda dialog: dialog.dismiss())
            delete.click()
            expect(delete).to_be_visible()
            capture('walkin-delete-mobile.png')
            page.once('dialog', lambda dialog: dialog.accept())
            delete.click()
            expect(page.get_by_role('status')).to_contain_text('Booking deleted')
            expect(page.locator(f'a.booking-reference[href="/bookings/{visitor_booking}/"]')).to_have_count(0)
            checks.append('Walk-in name books without account setup; name search and confirmed deletion work on mobile')

            page.set_viewport_size({'width':1440,'height':1000})
            visit('/gate/')
            capture('gate-desktop.png')
            checks.append('Admin and staff workspaces load correctly')
            page.set_viewport_size({'width':390,'height':844})
            visit('/dashboard/')
            page.get_by_role('button', name='Menu').click()
            expect(page.get_by_role('link', name='All bookings', exact=True)).to_be_visible()
            page.get_by_role('link', name='All bookings', exact=True).click()
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            visit(f'/bookings/{booking.pk}/')
            capture('booking-slip-mobile.png')
            visit('/penalties/')
            page.locator('#id_vehicle_no').fill(vehicle.vehicle_no)
            page.locator('#id_reason').fill('Staff browser penalty')
            page.locator('#id_amount').fill('75')
            page.get_by_role('button', name='Add penalty', exact=True).click()
            expect(page.locator('tr').filter(has_text='Staff browser penalty')).to_contain_text('Pending')
            expect(page.get_by_role('button', name='Mark paid')).to_have_count(0)
            capture('staff-penalties-mobile.png')
            page.get_by_role('button', name='Log out').click()
            visit('/login/')
            page.locator('#username').fill('previewcustomer')
            page.locator('#password').fill(new_password)
            page.get_by_role('button', name='Sign in', exact=True).click()
            visit('/penalties/')
            expect(page.locator('tr').filter(has_text='Staff browser penalty')).to_contain_text('Pending')
            expect(page.locator('tr').filter(has_text='Admin browser penalty')).to_contain_text('Paid')
            expect(page.locator('#penalty-form')).to_have_count(0)
            capture('customer-penalties-mobile.png')
            checks.append('Staff can issue penalties on mobile; customer sees own pending/paid records without management controls')
            page.get_by_role('button', name='Log out').click()
            capture('login-mobile.png')
            visit('/register/')
            capture('register-mobile.png')
            visit('/forgot-password/')
            capture('forgot-password-mobile.png')
            checks.append('Mobile navigation and all captured pages fit a 390px viewport')
            assert not browser_errors, browser_errors
            browser.close()
        print('BROWSER CHECKS PASSED:')
        for check in checks:
            print('- '+check)
        print('Screenshots and sample PDF: '+str(preview_dir))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        connections.close_all()
