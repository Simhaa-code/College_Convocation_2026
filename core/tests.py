from django.test import Client, SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from config.settings import _build_allowed_hosts
from .models import Event, Attendee, Seat, Allocation, AdmissionPass, Attendance


class AllowedHostsSettingsTests(SimpleTestCase):
    def test_vercel_and_configured_hosts_are_merged(self):
        hosts = _build_allowed_hosts("localhost,custom.example.com", "preview.vercel.app")

        self.assertEqual(
            hosts,
            [
                "127.0.0.1",
                "localhost",
                "collegeconvocation2026.vercel.app",
                "custom.example.com",
                "preview.vercel.app",
            ],
        )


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
