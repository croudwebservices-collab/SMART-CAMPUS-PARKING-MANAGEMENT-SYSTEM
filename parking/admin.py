# PURPOSE: Django/Unfold administration: configure table columns, search, filters and edit panels for each database model.
from django.contrib import admin
from django.contrib.auth.models import User
from unfold.admin import ModelAdmin

from .models import (
    Profile,
    ParkingZone,
    ParkingSlot,
    Vehicle,
    Booking,
    EntryExitLog,
    Penalty,
    Notice
)


# ==========================================
# PROFILE
# ==========================================

# Configure the Django admin list, filters and edit form for Profile records.
@admin.register(Profile)
class ProfileAdmin(ModelAdmin):

    list_display = (
        "user",
        "role",
        "phone",
        "department",
    )

    list_filter = (
        "role",
    )

    search_fields = (
        "user__username",
        "user__email",
        "phone",
        "department",
    )

    ordering = (
        "user__username",
    )

    fieldsets = (
        (
            "User Information",
            {
                "fields": (
                    "user",
                    "role",
                )
            },
        ),

        (
            "Contact Information",
            {
                "fields": (
                    "phone",
                    "department",
                )
            },
        ),
    )


# ==========================================
# PARKING ZONE
# ==========================================

# Configure the Django admin list, filters and edit form for ParkingZone records.
@admin.register(ParkingZone)
class ParkingZoneAdmin(ModelAdmin):

    list_display = (
        "name",
        "zone_type",
        "total_slots",
    )

    search_fields = (
        "name",
        "zone_type",
    )

    list_filter = (
        "zone_type",
    )

    ordering = (
        "name",
    )

    fieldsets = (
        (
            "Parking Zone Details",
            {
                "fields": (
                    "name",
                    "zone_type",
                )
            },
        ),
    )


# ==========================================
# PARKING SLOT
# ==========================================

# Configure the Django admin list, filters and edit form for ParkingSlot records.
@admin.register(ParkingSlot)
class ParkingSlotAdmin(ModelAdmin):

    list_display = (
        "slot_no",
        "zone",
        "status",
    )

    list_filter = (
        "zone",
        "status",
    )

    search_fields = (
        "slot_no",
        "zone__name",
    )

    ordering = (
        "zone",
        "slot_no",
    )

    fieldsets = (

        (
            "Parking Slot Information",
            {
                "fields": (
                    "zone",
                    "slot_no",
                    "status",
                )
            },
        ),

    )


# ==========================================
# VEHICLE
# ==========================================

# Configure the Django admin list, filters and edit form for Vehicle records.
@admin.register(Vehicle)
class VehicleAdmin(ModelAdmin):

    list_display = (
        "vehicle_no",
        "user",
        "vehicle_type",
        "model",
        "approved",
        "created_at",
    )

    list_filter = (
        "vehicle_type",
        "approved",
    )

    search_fields = (
        "vehicle_no",
        "user__username",
        "user__email",
        "model",
    )

    ordering = (
        "-created_at",
    )

    readonly_fields = (
        "created_at",
    )

    fieldsets = (

        (
            "Owner Information",
            {
                "fields": (
                    "user",
                )
            },
        ),

        (
            "Vehicle Information",
            {
                "fields": (
                    "vehicle_no",
                    "vehicle_type",
                    "model",
                )
            },
        ),

        (
            "Approval",
            {
                "fields": (
                    "approved",
                )
            },
        ),

        (
            "System Information",
            {
                "fields": (
                    "created_at",
                )
            },
        ),

    )


# ==========================================
# BOOKING
# ==========================================

# Configure the Django admin list, filters and edit form for Booking records.
@admin.register(Booking)
class BookingAdmin(ModelAdmin):

    list_display = (
        "id",
        "user",
        "vehicle",
        "slot",
        "booking_date",
        "from_time",
        "to_time",
        "status",
    )

    list_filter = (
        "status",
        "booking_date",
        "slot__zone",
    )

    search_fields = (
        "user__username",
        "vehicle__vehicle_no",
        "slot__slot_no",
    )

    ordering = (
        "-booking_date",
        "-from_time",
    )

    fieldsets = (

        (
            "Booking Information",
            {
                "fields": (
                    "user",
                    "vehicle",
                    "slot",
                )
            },
        ),

        (
            "Schedule",
            {
                "fields": (
                    "booking_date",
                    "from_time",
                    "to_time",
                )
            },
        ),

        (
            "Booking Status",
            {
                "fields": (
                    "status",
                )
            },
        ),

    )


# ==========================================
# ENTRY EXIT LOG
# ==========================================

# Configure the Django admin list, filters and edit form for EntryExitLog records.
@admin.register(EntryExitLog)
class EntryExitLogAdmin(ModelAdmin):

    list_display = (
        "vehicle",
        "booking",
        "guard",
        "entry_time",
        "exit_time",
        "status",
    )

    list_filter = (
        "status",
    )

    search_fields = (
        "vehicle__vehicle_no",
        "guard__username",
    )

    ordering = (
        "-entry_time",
    )

    readonly_fields = (
        "entry_time",
        "exit_time",
    )

    fieldsets = (

        (
            "Vehicle Information",
            {
                "fields": (
                    "vehicle",
                    "booking",
                    "guard",
                )
            },
        ),

        (
            "Entry Exit Details",
            {
                "fields": (
                    "entry_time",
                    "exit_time",
                    "status",
                )
            },
        ),

    )


# ==========================================
# PENALTY
# ==========================================

# Configure the Django admin list, filters and edit form for Penalty records.
@admin.register(Penalty)
class PenaltyAdmin(ModelAdmin):

    list_display = (
        "vehicle",
        "booking",
        "reason",
        "amount",
        "status",
        "created_at",
    )

    list_filter = (
        "status",
    )

    search_fields = (
        "vehicle__vehicle_no",
        "reason",
    )

    ordering = (
        "-created_at",
    )

    readonly_fields = (
        "created_at",
    )

    fieldsets = (

        (
            "Penalty Information",
            {
                "fields": (
                    "booking",
                    "vehicle",
                    "reason",
                    "amount",
                    "status",
                )
            },
        ),

        (
            "System Information",
            {
                "fields": (
                    "created_at",
                )
            },
        ),

    )


# ==========================================
# NOTICE
# ==========================================

# Configure the Django admin list, filters and edit form for Notice records.
@admin.register(Notice)
class NoticeAdmin(ModelAdmin):

    list_display = (
        "title",
        "active",
        "created_at",
    )

    list_filter = (
        "active",
    )

    search_fields = (
        "title",
        "message",
    )

    ordering = (
        "-created_at",
    )

    readonly_fields = (
        "created_at",
    )

    fieldsets = (

        (
            "Notice Information",
            {
                "fields": (
                    "title",
                    "message",
                    "active",
                )
            },
        ),

        (
            "System Information",
            {
                "fields": (
                    "created_at",
                )
            },
        ),

    )