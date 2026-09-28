# PURPOSE: HTTP controllers: check the signed-in role, validate forms, call booking services, and render pages or private downloads.
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.utils import timezone
from datetime import datetime, timedelta
from math import ceil
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction, IntegrityError, OperationalError
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_POST
from .services import slot_statuses, create_booking, create_staff_booking
from .forms import StaffBookingForm, ZoneForm, SlotForm, PenaltyForm
from reportlab.pdfgen import canvas
from .models import Profile, ParkingZone, ParkingSlot, Vehicle, Booking, EntryExitLog, Penalty, Notice
from .forms import RegisterForm, VehicleForm, BookingForm
from .decorators import role_required


# Send authenticated visitors to their dashboard and everyone else to sign-in.
def home(request):
    return redirect('dashboard') if request.user.is_authenticated else redirect('login')


# Validate self-registration, keep the default USER role and start a login session.
def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        Profile.objects.get_or_create(user=user, defaults={'role':'USER'})
        login(request, user)
        messages.success(request, 'Account created successfully. Welcome!')
        return redirect('dashboard')
    return render(request, 'core/register.html', {'form':form})


# Authenticate customers/staff; direct administrator accounts to the admin login portal.
def user_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username','').strip()
        password = request.POST.get('password','')
        user = authenticate(request, username=username, password=password)
        if user:
            profile, _ = Profile.objects.get_or_create(user=user)
            if user.is_superuser or profile.role == 'ADMIN':
                messages.info(request, 'Please use the Admin Login portal.')
                return redirect('admin_login')
            login(request, user)
            return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    return render(request, 'core/login.html')


# Allow only ADMIN or superuser accounts through the administrator portal.
def admin_login(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username','').strip()
        password = request.POST.get('password','')
        user = authenticate(request, username=username, password=password)
        if user:
            profile, _ = Profile.objects.get_or_create(user=user)
            if user.is_superuser or profile.role == 'ADMIN':
                login(request, user)
                return redirect('dashboard')
            messages.error(request, 'This account does not have administrator access.')
        else:
            messages.error(request, 'Invalid administrator credentials.')
    return render(request, 'core/admin_login.html', {'admin_portal': True})


# End the session after a CSRF-protected POST request.
@login_required
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


# Treat Django superusers as ADMIN; otherwise use the profile role with a USER fallback.
def get_role(user):
    if user.is_superuser:
        return 'ADMIN'
    return getattr(getattr(user,'profile',None),'role','USER')


# Render the dashboard selected by the role-specific context builder.
@login_required
def dashboard(request):
    from .dashboard import dashboard_context
    return render(request, 'core/dashboard.html', dashboard_context(request.user, get_role(request.user)))

# Render the current parking map; its frontend refreshes statuses periodically.
@login_required
def slots(request):
    return render(request, 'core/slots.html', {'live_slots': slot_statuses()})

# Return current or requested-window availability as JSON; reject incomplete/invalid time parameters.
@login_required
def slot_api(request):
    try:
        values = [request.GET.get(k) for k in ['booking_date', 'from_time', 'to_time']]
        if any(values):
            day = datetime.strptime(values[0], '%Y-%m-%d').date()
            start = datetime.strptime(values[1], '%H:%M').time()
            end = datetime.strptime(values[2], '%H:%M').time()
            if start >= end:
                raise ValueError()
            data = slot_statuses(day, start, end)
        else:
            data = slot_statuses()
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Choose a date and valid start/end times.'}, status=400)
    return JsonResponse({'slots': data})

# Register a vehicle for the signed-in user and list only that user's vehicles.
@login_required
def vehicles(request):
    form=VehicleForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        v=form.save(commit=False); v.user=request.user; v.vehicle_no=v.vehicle_no.strip().upper(); v.save()
        messages.success(request,'Vehicle registered successfully.')
        return redirect('vehicles')
    return render(request,'core/vehicles.html',{'form':form,'vehicles':request.user.vehicles.all()})


# Choose staff/customer form, validate ownership and availability, then redirect to the confirmed booking.
@login_required
def book_slot(request):
    staff = get_role(request.user) in ['ADMIN', 'GUARD']
    # Start with an editable future one-hour window so the slot picker works on arrival.
    start = (timezone.localtime() + timedelta(minutes=15)).replace(second=0, microsecond=0)
    if (start + timedelta(hours=1)).date() != start.date():
        start = (start + timedelta(days=1)).replace(hour=8, minute=0)
    end = start + timedelta(hours=1)
    initial = {'booking_date': request.GET.get('booking_date') or start.date(),
               'from_time': request.GET.get('from_time', start.strftime('%H:%M')),
               'to_time': request.GET.get('to_time', end.strftime('%H:%M')),
               'slot': request.GET.get('slot'), 'customer': request.GET.get('customer')}
    form = (StaffBookingForm if staff else BookingForm)(
        request.POST if request.method == 'POST' else None, initial=initial)
    if not staff:
        form.fields['vehicle'].queryset = request.user.vehicles.filter(approved=True)
    if request.method == 'POST' and form.is_valid():
        data = form.cleaned_data
        try:
            if staff:
                booking = create_staff_booking(data['customer'], data['slot'], data['booking_date'],
                    data['from_time'], data['to_time'], data['vehicle_no'], data['vehicle_type'])
            else:
                booking = create_booking(request.user, data['vehicle'], data['slot'],
                    data['booking_date'], data['from_time'], data['to_time'])
        except ValidationError as error:
            form.add_error(None, error)
        except (IntegrityError, OperationalError):
            form.add_error(None, 'Availability changed. Please refresh and try again.')
        else:
            messages.success(request, 'Booking confirmed! Download your slip or show this booking at the gate.')
            return redirect('booking_detail', pk=booking.pk)
    return render(request, 'core/book.html', {'form': form, 'staff_booking': staff})

# Apply owner/role scope first, then search/status filters and 20-row pagination.
@login_required
def my_bookings(request):
    bookings = Booking.objects.select_related('user', 'vehicle', 'slot__zone').order_by('-booking_date', '-from_time')
    staff = get_role(request.user) in ['ADMIN', 'GUARD']
    if not staff:
        bookings = bookings.filter(user=request.user)
    query = request.GET.get('q', '').strip()
    if query:
        matches = Q(vehicle__vehicle_no__icontains=query) | Q(user__username__icontains=query) | Q(user__first_name__icontains=query) | Q(user__last_name__icontains=query) | Q(slot__slot_no__icontains=query)
        # The header advertises booking search; accept the reference printed on slips.
        reference = query.upper().lstrip('#')
        if reference.startswith('PE-') and reference[3:].isascii() and reference[3:].isdigit():
            number = reference[3:].lstrip('0') or '0'
            if len(number) <= 19 and int(number) <= 9223372036854775807:
                matches |= Q(pk=int(number))
        bookings = bookings.filter(matches)
    status = request.GET.get('status', '')
    if status in dict(Booking.STATUS):
        bookings = bookings.filter(status=status)
    from django.core.paginator import Paginator
    return render(request, 'core/bookings.html', {'bookings': Paginator(bookings, 20).get_page(request.GET.get('page')), 'staff_booking': staff, 'q': query, 'status': status, 'statuses': Booking.STATUS})

# Lock the accessible reservation and cancel only BOOKED records; active visits cannot be cancelled.
@login_required
@require_POST
@transaction.atomic
def cancel_booking(request, pk):
    bookings = Booking.objects.select_for_update()
    if get_role(request.user) == 'USER':
        bookings = bookings.filter(user=request.user)
    booking = get_object_or_404(bookings, pk=pk)
    if booking.status == 'BOOKED':
        booking.status = 'CANCELLED'
        booking.save(update_fields=['status'])
        messages.success(request, 'Booking cancelled. The slot is available again for this time.')
    else:
        messages.error(request, 'Only a booked reservation can be cancelled.')
    return redirect('my_bookings')

@role_required('ADMIN', 'GUARD')
@require_POST
@transaction.atomic
def delete_booking(request, pk):
    booking = get_object_or_404(Booking.objects.select_for_update(), pk=pk)
    if booking.status == 'ACTIVE' or EntryExitLog.objects.filter(booking=booking, status='INSIDE').exists():
        messages.error(request, 'Check out the vehicle before deleting this booking.')
        return redirect('my_bookings')
    # Keep penalties visible to the vehicle owner after their optional booking link clears.
    Penalty.objects.filter(booking=booking, vehicle__isnull=True).update(vehicle=booking.vehicle)
    booking.delete()
    messages.success(request, 'Booking deleted. Vehicle, penalty and gate records were kept.')
    return redirect('my_bookings')


# Validate staff gate actions and atomically update visit, booking, slot and late-exit penalty records.
@role_required('ADMIN', 'GUARD')
@transaction.atomic
def gate(request):
    if request.method == 'POST':
        number = ''.join(request.POST.get('vehicle_no', '').upper().split())
        vehicle = Vehicle.objects.filter(vehicle_no__iexact=number).first()
        if not vehicle:
            messages.error(request, 'Register the vehicle and book a slot first.')
            return redirect('gate')
        now = timezone.localtime()
        log = EntryExitLog.objects.select_for_update().filter(vehicle=vehicle, status='INSIDE').first()
        if request.POST.get('action') == 'entry':
            pending = Booking.objects.select_for_update().filter(
                vehicle=vehicle, booking_date=now.date(), status='BOOKED').order_by('from_time', 'pk')
            # Prefer a matching reservation; otherwise allow early/late entry today.
            booking = pending.filter(from_time__lte=now.time(), to_time__gt=now.time()).first() or pending.first()
            # Approval can be withdrawn after booking; recheck it at entry only.
            if not vehicle.approved or not vehicle.user.is_active:
                messages.error(request, 'Vehicle approval and an active customer account are required for entry.')
            elif log:
                messages.error(request, 'Vehicle is already inside.')
            elif not booking:
                messages.error(request, 'No pending booking for today. Create a booking for today before entry.')
            elif Booking.objects.filter(slot=booking.slot, status='ACTIVE').exists():
                messages.error(request, 'This slot is still occupied. Please wait for checkout.')
            else:
                EntryExitLog.objects.create(vehicle=vehicle, booking=booking, guard=request.user, entry_time=now)
                booking.status = 'ACTIVE'
                booking.save(update_fields=['status'])
                ParkingSlot.objects.filter(pk=booking.slot_id).update(status='OCCUPIED')
                messages.success(request, 'Check-in complete.')
        elif request.POST.get('action') == 'exit':
            if not log:
                messages.error(request, 'No active entry found.')
            else:
                log.exit_time, log.status = now, 'EXITED'
                log.save()
                if log.booking:
                    booking = log.booking
                    end = timezone.make_aware(datetime.combine(booking.booking_date, booking.to_time))
                    if now > end:
                        Penalty.objects.create(booking=booking, vehicle=vehicle, reason='Late exit', amount=50 * ceil((now-end).total_seconds()/3600))
                    booking.status = 'COMPLETED'
                    booking.save(update_fields=['status'])
                    ParkingSlot.objects.filter(pk=booking.slot_id).update(status='AVAILABLE')
                messages.success(request, 'Check-out complete. Slot released.')
        else:
            messages.error(request, 'Invalid gate action.')
        return redirect('gate')
    return render(request, 'core/gate.html', {'logs': EntryExitLog.objects.filter(status='INSIDE').select_related('vehicle', 'booking__slot__zone')})

# Create customer/staff accounts within the caller's role permissions and list eligible active accounts.
@role_required('ADMIN', 'GUARD')
def people(request):
    admin = get_role(request.user) == 'ADMIN'
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            user = form.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            profile.role = 'GUARD' if admin and request.POST.get('role') == 'GUARD' else 'USER'
            profile.save()
        messages.success(request, 'Account created. Share the username and password with the account owner.')
        return redirect('people')
    users = User.objects.filter(is_active=True, is_superuser=False, profile__role__in=['USER', 'GUARD'] if admin else ['USER']).select_related('profile').order_by('-date_joined')
    return render(request, 'core/people.html', {'form': form, 'people': users, 'is_admin': admin})

# Process separate administrator forms for zone creation and space creation.
@role_required('ADMIN')
def manage_parking(request):
    action = request.POST.get('action')
    zone_form = ZoneForm(request.POST if action == 'zone' else None)
    slot_form = SlotForm(request.POST if action == 'slot' else None)
    form = zone_form if action == 'zone' else slot_form
    if request.method == 'POST' and action in ['zone', 'slot'] and form.is_valid():
        form.save()
        messages.success(request, 'Parking configuration saved.')
        return redirect('manage_parking')
    return render(request, 'core/manage_parking.html', {'zone_form': zone_form, 'slot_form': slot_form, 'zones': ParkingZone.objects.prefetch_related('slots')})

# Build administrator summary counts and recent penalties using the same customer eligibility as the dashboard.
@role_required('ADMIN')
def reports(request):
    ctx={'zone_stats':ParkingZone.objects.annotate(slots_count=Count('slots')),'penalties':Penalty.objects.order_by('-created_at')[:20],'total_bookings':Booking.objects.count(),'active_bookings':Booking.objects.filter(status='ACTIVE').count(),'total_users':Profile.objects.filter(role='USER', user__is_superuser=False, user__is_active=True).count()}
    return render(request,'core/reports.html',ctx)


# Stream a small administrator summary PDF without writing a public file.
@role_required('ADMIN')
def report_pdf(request):
    response=HttpResponse(content_type='application/pdf'); response['Content-Disposition']='attachment; filename="parking_report.pdf"'
    p=canvas.Canvas(response); p.setTitle('Smart Campus Parking Report')
    lines=['SMART CAMPUS PARKING MANAGEMENT SYSTEM - REPORT',f'Total Bookings: {Booking.objects.count()}',f'Available Slots: {sum(s["status"] == "AVAILABLE" for s in slot_statuses())}',f'Occupied Slots: {sum(s["status"] == "OCCUPIED" for s in slot_statuses())}',f'Pending Penalties: {Penalty.objects.filter(status="PENDING").count()}']
    y=800
    for line in lines: p.drawString(50,y,line); y-=30
    p.showPage(); p.save(); return response


# Staff issue penalties; administrators record received payments; customers see their own.
@login_required
def penalties(request):
    role = get_role(request.user)
    manager = role in ['ADMIN', 'GUARD']
    form = PenaltyForm()
    if request.method == 'POST':
        if not manager:
            raise PermissionDenied
        action = request.POST.get('action')
        if action == 'create':
            form = PenaltyForm(request.POST)
            if form.is_valid():
                form.save()
                messages.success(request, 'Penalty added. The customer can see it in their account.')
                return redirect('penalties')
        elif action == 'mark_paid':
            if role != 'ADMIN':
                raise PermissionDenied
            penalty_id = request.POST.get('penalty_id', '')
            if not penalty_id.isascii() or not penalty_id.isdigit() or len(penalty_id) > 18:
                return HttpResponseBadRequest('Invalid penalty reference.')
            penalty = get_object_or_404(Penalty, pk=int(penalty_id))
            changed = Penalty.objects.filter(pk=penalty.pk, status='PENDING').update(status='PAID')
            messages.success(request, 'Payment recorded.' if changed else 'This penalty is already paid.')
            return redirect('penalties')
        else:
            return HttpResponseBadRequest('Invalid penalty action.')
    qs = Penalty.objects.select_related('vehicle__user', 'booking__user')
    if not manager:
        qs = qs.filter(Q(vehicle__user=request.user) | Q(booking__user=request.user)).distinct()
    return render(request, 'core/penalties.html', {
        'penalties': qs.order_by('-created_at'), 'penalty_form': form,
        'can_issue_penalty': manager, 'can_record_payment': role == 'ADMIN'})


# Centralize booking ownership restrictions for both detail pages and PDF downloads.
def accessible_booking(request, pk):
    bookings = Booking.objects.select_related('user', 'vehicle', 'slot__zone')
    if get_role(request.user) not in ['ADMIN', 'GUARD']:
        bookings = bookings.filter(user=request.user)
    return get_object_or_404(bookings, pk=pk)


# Show one accessible booking and mark its response private/non-cacheable.
@login_required
def booking_detail(request, pk):
    response = render(request, 'core/booking_detail.html', {'booking': accessible_booking(request, pk)})
    response['Cache-Control'] = 'private, no-store'
    return response


# Generate an authorized booking PDF download with private cache and content-type headers.
@login_required
def booking_slip(request, pk):
    from .pdf import booking_pdf
    booking = accessible_booking(request, pk)
    response = HttpResponse(booking_pdf(booking), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="Smart Campus Parking Management System-PE-{booking.pk:06d}.pdf"'
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
