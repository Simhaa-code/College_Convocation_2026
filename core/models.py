import secrets
from django.db import models
from django.utils import timezone
def generate_pass_token():
    return secrets.token_urlsafe(32)

class Event(models.Model):
    name = models.CharField(max_length=180, default="College Convocation")
    institution = models.CharField(max_length=180, default="Example College")
    event_date = models.DateField(null=True, blank=True)
    is_checkin_open = models.BooleanField(default=True)
    def __str__(self): return self.name

class Attendee(models.Model):
    STUDENT = "STUDENT"
    PARENT = "PARENT"
    TYPE_CHOICES = [(STUDENT, "Student"), (PARENT, "Parent")]
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="attendees")
    attendee_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default=STUDENT)
    name = models.CharField(max_length=160)
    student_id = models.CharField(max_length=40, blank=True, db_index=True)
    department = models.CharField(max_length=100, blank=True)
    course = models.CharField(max_length=100, blank=True)
    email = models.EmailField()
    parent_count = models.PositiveSmallIntegerField(default=0, help_text="For student records, number of accompanying parents.")
    linked_student = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="parents")
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["attendee_type", "name"]
    def __str__(self): return f"{self.name} ({self.student_id or self.attendee_type})"


class Seat(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="seats")
    block = models.CharField(max_length=12)
    row = models.PositiveSmallIntegerField()
    number = models.PositiveSmallIntegerField()
    is_active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["event", "block", "row", "number"], name="unique_event_seat")]
        ordering = ["block", "row", "number"]
    @property
    def label(self): return f"{self.block}-{self.row:02d}-{self.number:03d}"
    def __str__(self): return self.label

class Allocation(models.Model):
    attendee = models.OneToOneField(Attendee, on_delete=models.CASCADE, related_name="allocation")
    seat = models.OneToOneField(Seat, on_delete=models.PROTECT, related_name="allocation")
    allocated_at = models.DateTimeField(auto_now_add=True)

class AdmissionPass(models.Model):
    attendee = models.OneToOneField(Attendee, on_delete=models.CASCADE, related_name="admission_pass")
    # Random bearer token; do not encode personal information in the QR.
    token = models.CharField(max_length=64, unique=True, default=generate_pass_token)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Attendance(models.Model):
    admission_pass = models.OneToOneField(AdmissionPass, on_delete=models.PROTECT, related_name="attendance")
    checked_in_at = models.DateTimeField(default=timezone.now)
    gate = models.CharField(max_length=40, default="MAIN")
    scanner_user = models.CharField(max_length=100, blank=True)
    class Meta:
        ordering = ["-checked_in_at"]
