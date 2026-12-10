from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from .models import Event, Attendee, Seat, Allocation, AdmissionPass, Attendance

class AttendanceFlowTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="gate", password="test-pass-123", is_staff=True)
        self.client = Client()
        self.client.login(username="gate", password="test-pass-123")
        self.event = Event.objects.create(name="Test Convocation")
        self.attendee = Attendee.objects.create(event=self.event, name="Test Student", student_id="T001", email="test@example.com")
        self.seat = Seat.objects.create(event=self.event, block="A", row=1, number=1)
        Allocation.objects.create(attendee=self.attendee, seat=self.seat)
        self.pass_obj = AdmissionPass.objects.create(attendee=self.attendee, token="test-token-unique")

    def test_scan_and_duplicate(self):
        first = self.client.post("/api/scan/", data='{"token":"test-token-unique"}', content_type="application/json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(first.json()["status"], "PRESENT")
        second = self.client.post("/api/scan/", data='{"token":"test-token-unique"}', content_type="application/json")
        self.assertEqual(second.status_code, 409)
        self.assertEqual(second.json()["status"], "ALREADY_CHECKED_IN")
        self.assertEqual(Attendance.objects.count(), 1)
