# PURPOSE: Input validation and Bootstrap widgets. Customer booking selects an owned vehicle; staff booking accepts username and vehicle number.
from decimal import Decimal
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from .models import Vehicle, Booking, Penalty

# Share Bootstrap input classes across Django forms.
class BootstrapFormMixin:
    # Attach common form-control styling to every field widget.
    def apply_bootstrap(self):
        for field in self.fields.values():
            css = field.widget.attrs.get('class', '')
            widget_class = 'form-select' if isinstance(field.widget, forms.Select) else 'form-control'
            field.widget.attrs['class'] = (css + ' ' + widget_class).strip()

# Create accounts using Django's password validation plus email and optional name fields.
class RegisterForm(BootstrapFormMixin, UserCreationForm):
    email = forms.EmailField()
    first_name = forms.CharField(max_length=30, required=False)
    last_name = forms.CharField(max_length=30, required=False)
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta:
        model = User
        fields = ('username','first_name','last_name','email','password1','password2')
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.apply_bootstrap()
        self.fields['username'].widget.attrs['placeholder']='Choose username'
        self.fields['email'].widget.attrs['placeholder']='Email address'

# Validate customer vehicle registration and reject duplicate normalized numbers.
class VehicleForm(BootstrapFormMixin, forms.ModelForm):
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta:
        model=Vehicle
        fields=('vehicle_no','vehicle_type','model')
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs); self.apply_bootstrap()
        self.fields['vehicle_no'].widget.attrs['placeholder']='DL 01 AB 1234'
        self.fields['model'].widget.attrs['placeholder']='e.g. Honda City'

    # Normalize the plate by uppercasing and removing spaces; registration additionally checks duplicates.
    def clean_vehicle_no(self):
        number = ''.join(self.cleaned_data['vehicle_no'].upper().split())
        if Vehicle.objects.filter(vehicle_no__iexact=number).exists():
            raise forms.ValidationError('This vehicle is already registered.')
        return number

# Customer reservation fields; the view limits the vehicle choices to approved owned vehicles.
class BookingForm(BootstrapFormMixin, forms.ModelForm):
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta:
        model=Booking
        fields=('vehicle','slot','booking_date','from_time','to_time')
        widgets={
            'booking_date':forms.DateInput(attrs={'type':'date'}),
            'from_time':forms.TimeInput(attrs={'type':'time'}),
            'to_time':forms.TimeInput(attrs={'type':'time'}),
        }
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.order_fields(['vehicle', 'booking_date', 'from_time', 'to_time', 'slot'])
        self.fields['slot'].empty_label = 'Choose an available space'
        self.fields['slot'].widget.attrs['aria-describedby'] = 'slot-help'
        self.apply_bootstrap()


# Staff reservation fields: typed customer username and vehicle number, followed by schedule and slot.
class StaffBookingForm(BookingForm):
    customer = forms.CharField(max_length=150, label='Customer name / existing username',
                               widget=forms.TextInput(attrs={'placeholder': 'Enter customer name or existing username'}))
    vehicle_no = forms.CharField(max_length=30, label='Vehicle number',
                                 widget=forms.TextInput(attrs={'placeholder': 'DL 01 AB 1234'}))
    vehicle_type = forms.ChoiceField(choices=Vehicle.TYPES)

    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta(BookingForm.Meta):
        fields = ('slot', 'booking_date', 'from_time', 'to_time')

    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            customer_id = self.initial.get('customer')
            if str(customer_id).isdigit():
                customer = User.objects.filter(
                    pk=customer_id, profile__role='USER', is_active=True, is_superuser=False
                ).first()
                self.initial['customer'] = (customer.username if customer.has_usable_password() else customer.get_full_name() or customer.username) if customer else ''
        self.order_fields(['customer', 'vehicle_no', 'vehicle_type', 'booking_date', 'from_time', 'to_time', 'slot'])
        self.apply_bootstrap()

    def clean_customer(self):
        return ' '.join(self.cleaned_data['customer'].split())

    def clean(self):
        data = super().clean()
        if data.get('customer') and data.get('vehicle_no'):
            from .services import resolve_staff_customer
            try:
                resolve_staff_customer(data['customer'], data['vehicle_no'])
            except forms.ValidationError as error:
                self.add_error('customer', error)
        return data

    # Normalize the plate by uppercasing and removing spaces; registration additionally checks duplicates.
    def clean_vehicle_no(self):
        return ''.join(self.cleaned_data['vehicle_no'].upper().split())

# Administrator form for naming a parking zone and its type.
class ZoneForm(BootstrapFormMixin, forms.ModelForm):
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta:
        from .models import ParkingZone
        model = ParkingZone
        fields = ['name', 'zone_type']
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()

# Administrator form for creating a numbered space inside a zone.
class SlotForm(BootstrapFormMixin, forms.ModelForm):
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta:
        from .models import ParkingSlot
        model = ParkingSlot
        fields = ['zone', 'slot_no']
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()


from django.contrib.auth.forms import PasswordResetForm, SetPasswordForm

# Styled email field for the password-reset request screen.
class RecoveryEmailForm(BootstrapFormMixin, PasswordResetForm):
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()
        self.fields['email'].widget.attrs.update({'placeholder': 'you@example.com', 'autocomplete': 'email', 'autofocus': True})

# Styled new-password fields using Django's password validation.
class RecoveryPasswordForm(BootstrapFormMixin, SetPasswordForm):
    # Initialize the form and configure field styling, ordering or customer-prefill behavior.
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()
        for field in self.fields.values():
            field.widget.attrs['autocomplete'] = 'new-password'


class PenaltyForm(BootstrapFormMixin, forms.Form):
    vehicle_no = forms.CharField(max_length=30, label='Vehicle number',
        widget=forms.TextInput(attrs={'placeholder': 'DL 01 AB 1234'}))
    booking_reference = forms.CharField(required=False, max_length=30,
        label='Booking reference (optional)',
        widget=forms.TextInput(attrs={'placeholder': 'PE-000001'}))
    reason = forms.CharField(max_length=200,
        widget=forms.Textarea(attrs={'rows': 2, 'placeholder': 'Describe the parking violation'}))
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=Decimal("0.01"),
        label='Amount (INR)', widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0.01'}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.apply_bootstrap()

    def clean_vehicle_no(self):
        number = ''.join(self.cleaned_data['vehicle_no'].upper().split())
        vehicle = Vehicle.objects.filter(vehicle_no__iexact=number).first()
        if not vehicle:
            raise forms.ValidationError('No registered vehicle has this number.')
        return vehicle

    def clean_booking_reference(self):
        value = self.cleaned_data['booking_reference'].strip().upper().lstrip('#')
        if not value:
            return None
        if value.startswith('PE-'):
            value = value[3:]
        if not value.isascii() or not value.isdigit() or len(value.lstrip('0')) > 18:
            raise forms.ValidationError('Enter a valid booking reference, such as PE-000001.')
        booking = Booking.objects.filter(pk=int(value)).first()
        if not booking:
            raise forms.ValidationError('Booking not found.')
        return booking

    def clean(self):
        data = super().clean()
        booking, vehicle = data.get('booking_reference'), data.get('vehicle_no')
        if booking and vehicle and booking.vehicle_id != vehicle.pk:
            self.add_error('booking_reference', 'This booking belongs to a different vehicle.')
        return data

    def save(self):
        return Penalty.objects.create(vehicle=self.cleaned_data['vehicle_no'],
            booking=self.cleaned_data['booking_reference'], reason=self.cleaned_data['reason'],
            amount=self.cleaned_data['amount'], status='PENDING')
