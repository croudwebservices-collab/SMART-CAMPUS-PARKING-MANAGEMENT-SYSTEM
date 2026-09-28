# PURPOSE: Shared template variables: page title, current portal role and display label for the sidebar/header.
from .views import get_role


# Supply shared sidebar/header labels from the resolved URL and effective account role.
def portal(request):
    role = get_role(request.user) if request.user.is_authenticated else None
    page = request.resolver_match.url_name if request.resolver_match else ''
    titles = {'dashboard': 'Dashboard', 'slots': 'Parking spaces', 'book_slot': 'New booking',
              'my_bookings': 'My bookings' if role == 'USER' else 'All bookings',
              'booking_detail': 'Booking details', 'vehicles': 'My vehicles',
              'gate': 'Gate management', 'people': 'Customers & staff' if role == 'ADMIN' else 'Customers',
              'manage_parking': 'Zones & spaces', 'reports': 'Reports & analytics', 'penalties': 'Penalties'}
    return {'portal_role': role, 'page_title': titles.get(page, 'Smart Campus Parking Management System'),
            'role_label': {'ADMIN': 'Administrator', 'GUARD': 'Staff', 'USER': 'Customer'}.get(role, 'Customer')}
