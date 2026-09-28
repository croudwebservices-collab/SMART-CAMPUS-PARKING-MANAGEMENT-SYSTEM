# PURPOSE: Database structure: customers have profiles and vehicles; bookings connect a vehicle to a dated slot; gate logs and penalties record the visit.
from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator

# Role/contact extension for Django User; one profile belongs to one user.
class Profile(models.Model):
    ROLE_CHOICES=[('ADMIN','Admin'),('GUARD','Security Guard'),('USER','Vehicle Owner')]
    user=models.OneToOneField(User,on_delete=models.CASCADE)
    role=models.CharField(max_length=10,choices=ROLE_CHOICES,default='USER')
    phone=models.CharField(max_length=20,blank=True)
    department=models.CharField(max_length=100,blank=True)
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return f'{self.user.username} ({self.role})'

# A named parking area containing multiple numbered spaces.
class ParkingZone(models.Model):
    name=models.CharField(max_length=50,unique=True)
    zone_type=models.CharField(max_length=50,default='General')
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return self.name
    # Count spaces belonging to this parking zone.
    @property
    def total_slots(self): return self.slots.count()

# A numbered space unique within its zone; live status is calculated from reservations.
class ParkingSlot(models.Model):
    STATUS=[('AVAILABLE','Available'),('OCCUPIED','Occupied'),('RESERVED','Reserved')]
    zone=models.ForeignKey(ParkingZone,related_name='slots',on_delete=models.CASCADE)
    slot_no=models.CharField(max_length=30)
    status=models.CharField(max_length=12,choices=STATUS,default='AVAILABLE')
    # Django metadata: model fields/widgets or database uniqueness configuration.
    class Meta: unique_together=('zone','slot_no')
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return f'{self.zone.name}-{self.slot_no}'

# A uniquely numbered vehicle owned by a user, with vehicle type and approval flag.
class Vehicle(models.Model):
    TYPES=[('CAR','Car'),('BIKE','Bike'),('OTHER','Other')]
    user=models.ForeignKey(User,related_name='vehicles',on_delete=models.CASCADE)
    vehicle_no=models.CharField(max_length=30,unique=True)
    vehicle_type=models.CharField(max_length=10,choices=TYPES,default='CAR')
    model=models.CharField(max_length=100,blank=True)
    approved=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return self.vehicle_no

# A user/vehicle/slot reservation for one date and time interval, with its visit lifecycle status.
class Booking(models.Model):
    STATUS=[('BOOKED','Booked'),('ACTIVE','Active'),('COMPLETED','Completed'),('CANCELLED','Cancelled')]
    user=models.ForeignKey(User,on_delete=models.CASCADE)
    vehicle=models.ForeignKey(Vehicle,on_delete=models.CASCADE)
    slot=models.ForeignKey(ParkingSlot,on_delete=models.PROTECT)
    booking_date=models.DateField()
    from_time=models.TimeField()
    to_time=models.TimeField()
    status=models.CharField(max_length=12,choices=STATUS,default='BOOKED')
    created_at=models.DateTimeField(auto_now_add=True)
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return f'#{self.id} {self.vehicle} {self.slot}'

# Physical arrival/departure record linking a vehicle, optional reservation and staff operator.
class EntryExitLog(models.Model):
    vehicle=models.ForeignKey(Vehicle,on_delete=models.CASCADE)
    booking=models.ForeignKey(Booking,null=True,blank=True,on_delete=models.SET_NULL)
    guard=models.ForeignKey(User,related_name='guard_logs',on_delete=models.SET_NULL,null=True,blank=True)
    entry_time=models.DateTimeField(null=True,blank=True)
    exit_time=models.DateTimeField(null=True,blank=True)
    status=models.CharField(max_length=20,default='INSIDE')
    # Return a short readable label for admin pages, forms and related-object displays.
    def __str__(self): return f'{self.vehicle} - {self.status}'

# A charge record for a booking/vehicle, with pending/paid state; no payment gateway is implemented.
class Penalty(models.Model):
    STATUS=[('PENDING','Pending'),('PAID','Paid')]
    booking=models.ForeignKey(Booking,null=True,blank=True,on_delete=models.SET_NULL)
    vehicle=models.ForeignKey(Vehicle,null=True,blank=True,on_delete=models.SET_NULL)
    reason=models.CharField(max_length=200)
    amount=models.DecimalField(max_digits=10,decimal_places=2,validators=[MinValueValidator(0)])
    status=models.CharField(max_length=10,choices=STATUS,default='PENDING')
    created_at=models.DateTimeField(auto_now_add=True)

# An administrator-managed announcement displayed on role dashboards when active.
class Notice(models.Model):
    title=models.CharField(max_length=200)
    message=models.TextField()
    active=models.BooleanField(default=True)
    created_at=models.DateTimeField(auto_now_add=True)
