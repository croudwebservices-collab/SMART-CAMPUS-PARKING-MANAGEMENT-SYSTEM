# PURPOSE: Application route map: URL names connect templates and redirects to page, API and download handlers.
from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .auth_views import RecoveryView
from .forms import RecoveryPasswordForm
urlpatterns=[
    path('forgot-password/', RecoveryView.as_view(), name='password_reset'),
    path('forgot-password/sent/', auth_views.PasswordResetDoneView.as_view(template_name='core/password_reset_done.html'), name='password_reset_done'),
    path('reset-password/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(template_name='core/password_reset_confirm.html', form_class=RecoveryPasswordForm), name='password_reset_confirm'),
    path('reset-password/complete/', auth_views.PasswordResetCompleteView.as_view(template_name='core/password_reset_complete.html'), name='password_reset_complete'),
    path('bookings/<int:pk>/', views.booking_detail, name='booking_detail'),
    path('bookings/<int:pk>/slip.pdf', views.booking_slip, name='booking_slip'),
    path('bookings/<int:pk>/cancel/', views.cancel_booking, name='cancel_booking'),
    path('bookings/<int:pk>/delete/', views.delete_booking, name='delete_booking'),
    path('people/', views.people, name='people'),
    path('manage-parking/', views.manage_parking, name='manage_parking'),
    path('',views.home,name='home'),
    path('register/',views.register,name='register'),
    path('login/',views.user_login,name='login'),
    path('admin-login/',views.admin_login,name='admin_login'),
    path('logout/',views.logout_view,name='logout'),
    path('dashboard/',views.dashboard,name='dashboard'),
    path('slots/',views.slots,name='slots'),
    path('api/slots/',views.slot_api,name='slot_api'),
    path('vehicles/',views.vehicles,name='vehicles'),
    path('book/',views.book_slot,name='book_slot'),
    path('bookings/',views.my_bookings,name='my_bookings'),
    path('penalties/',views.penalties,name='penalties'),
    path('gate/',views.gate,name='gate'),
    path('reports/',views.reports,name='reports'),
    path('reports/pdf/',views.report_pdf,name='report_pdf'),
]
