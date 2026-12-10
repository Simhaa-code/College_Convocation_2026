from django.contrib import admin
from .models import Event, Attendee, Seat, Allocation, AdmissionPass, Attendance

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("name", "institution", "event_date", "is_checkin_open")
    list_editable = ("is_checkin_open",)

@admin.register(Attendee)
class AttendeeAdmin(admin.ModelAdmin):
    list_display = ("name", "student_id", "attendee_type", "department", "email", "parent_count")
    list_filter = ("event", "attendee_type", "department")
    search_fields = ("name", "student_id", "email")

@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ("event", "block", "row", "number", "is_active")
    list_filter = ("event", "block")

admin.site.register(Allocation)
admin.site.register(AdmissionPass)
admin.site.register(Attendance)
