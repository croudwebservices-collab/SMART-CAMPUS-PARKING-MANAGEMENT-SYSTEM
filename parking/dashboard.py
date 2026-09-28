# PURPOSE: Build role-specific dashboard data from bookings, vehicles, zones and gate logs; customer history is filtered by owner.
"""Dashboard summaries derived from actual bookings and gate movements."""
from datetime import timedelta
from django.db.models import Count, Q
from django.db.models.functions import Coalesce
from django.utils import timezone
from .models import Booking, EntryExitLog, Notice, ParkingZone, Profile
from .services import slot_statuses


# Compute common occupancy, then add private customer data or staff/admin summaries.
def dashboard_context(user, role):
    now = timezone.localtime()
    today = now.date()
    live = slot_statuses()
    counts = {status: sum(slot['status'] == status for slot in live)
              for status in ['AVAILABLE', 'OCCUPIED', 'RESERVED']}
    total = len(live)
    zones = {zone.name: {'name': zone.name, 'type': zone.zone_type, 'total': 0,
             'available': 0, 'occupied': 0, 'reserved': 0, 'slots': []}
             for zone in ParkingZone.objects.order_by('name')}
    for slot in live:
        zone = zones[slot['zone']]
        zone['total'] += 1
        zone[slot['status'].lower()] += 1
        zone['slots'].append(slot)
    for zone in zones.values():
        zone['used_percent'] = round(100 * (zone['occupied'] + zone['reserved']) / zone['total']) if zone['total'] else 0
        zone['first_available'] = next((slot['id'] for slot in zone['slots'] if slot['status'] == 'AVAILABLE'), None)
    bookings = Booking.objects.select_related('user', 'vehicle', 'slot__zone')
    context = {
        'role': role, 'updated_at': now, 'total_slots': total,
        'available': counts['AVAILABLE'], 'occupied': counts['OCCUPIED'], 'reserved': counts['RESERVED'],
        'zone_summaries': list(zones.values()), 'zone_count': len(zones), 'live_slots': live,
        'notices': Notice.objects.filter(active=True).order_by('-created_at')[:3],
        'dashboard_template': {'ADMIN': 'core/dashboards/admin.html', 'GUARD': 'core/dashboards/staff.html'}.get(role, 'core/dashboards/customer.html'),
    }
    # Customer summaries must never include another account's booking history.
    if role not in ['ADMIN', 'GUARD']:
        bookings = bookings.filter(user=user)
        future_window = Q(booking_date__gt=today) | Q(booking_date=today, to_time__gt=now.time())
        upcoming = bookings.filter(status='BOOKED').filter(future_window).order_by('booking_date', 'from_time')
        active = bookings.filter(status='ACTIVE').order_by('booking_date', 'from_time').first()
        start = (now + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
        end = start + timedelta(hours=1)
        if start.date() != end.date():
            start = end.replace(hour=8)
            end = start + timedelta(hours=1)
        context.update({
            'bookings': bookings.order_by('-created_at')[:4],
            'next_booking': active or upcoming.first(), 'upcoming_count': upcoming.count(),
            'my_vehicles': user.vehicles.count(), 'my_completed': bookings.filter(status='COMPLETED').count(),
            'my_booking_count': bookings.count(), 'min_date': today.isoformat(),
            'search_date': start.date().isoformat(), 'search_start': start.strftime('%H:%M'), 'search_end': end.strftime('%H:%M'),
        })
        return context
    # Staff/admin counters include the whole site, unlike customer counters above.
    today_bookings = bookings.filter(booking_date=today)
    context.update({
        'today_bookings': today_bookings.count(),
        'expected_today': today_bookings.filter(status='BOOKED', to_time__gt=now.time()).count(),
        'entries_today': EntryExitLog.objects.filter(entry_time__date=today).count(),
        'exits_today': EntryExitLog.objects.filter(exit_time__date=today).count(),
        'users_count': Profile.objects.filter(role='USER', user__is_superuser=False, user__is_active=True).count(),
        'guards_count': Profile.objects.filter(role='GUARD', user__is_superuser=False, user__is_active=True).count(),
        'bookings': bookings.order_by('-created_at')[:5],
    })
    if role == 'GUARD':
        context.update({
            'arrival_queue': bookings.filter(Q(status='ACTIVE') | Q(status='BOOKED', booking_date=today, to_time__gt=now.time())).order_by('booking_date', 'from_time')[:6],
            'gate_activity': EntryExitLog.objects.select_related('vehicle', 'booking__slot__zone').annotate(activity_time=Coalesce('exit_time', 'entry_time')).order_by('-activity_time')[:4],
        })
    else:
        # Include zero-booking days and scale bars relative to the busiest day.
        first_day = today - timedelta(days=6)
        daily = {row['booking_date']: row['count'] for row in bookings.filter(booking_date__range=(first_day, today)).values('booking_date').annotate(count=Count('id'))}
        maximum = max(daily.values(), default=0) or 1
        week = []
        for offset in range(7):
            day = first_day + timedelta(days=offset)
            value = daily.get(day, 0)
            week.append({'label': day.strftime('%a'), 'date': day.strftime('%d %b'), 'value': value,
                         'height': round(value / maximum * 100), 'today': day == today})
        context.update({'week': week, 'week_total': sum(daily.values()), 'week_start': first_day,
                        'allocation_percent': round((total-counts['AVAILABLE'])/total*100) if total else 0,
                        'occupied_arc': round(counts['OCCUPIED']/total*100, 2) if total else 0,
                        'reserved_arc': round((counts['OCCUPIED']+counts['RESERVED'])/total*100, 2) if total else 0})
    return context
