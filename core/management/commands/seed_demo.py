from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import Event, Attendee, Seat, Allocation
from core.services import get_or_create_pass
import random

class Command(BaseCommand):
    help = "Create a demo convocation dataset, auditorium seats and allocations."

    def add_arguments(self, parser):
        parser.add_argument("--students", type=int, default=100)
        parser.add_argument("--seats", type=int, default=250)
        parser.add_argument("--email", type=str, default="tester@example.com", help="Email to use for seeded student records")

    @transaction.atomic
    def handle(self, *args, **opts):
        Event.objects.all().delete()
        event = Event.objects.create(name="Demo Convocation 2026", institution="ABC Engineering College")
        count = opts["students"]
        for i in range(1, count + 1):
            student = Attendee.objects.create(
                event=event, attendee_type="STUDENT",
                name=f"Student {i:04d}", student_id=f"ABC22CS{i:04d}",
                department=["Computer Science", "Electronics", "Mechanical", "Civil"][i % 4],
                course="B.E.", email=opts["email"], parent_count=random.choice([0, 1, 2])
            )
            get_or_create_pass(student)
        # Create seat grid: blocks A-D, 10 seats per row, numbered by row.
        for i in range(opts["seats"]):
            block = chr(65 + ((i // 60) % 4))
            within = i % 60
            Seat.objects.create(event=event, block=block, row=(within // 10) + 1, number=(within % 10) + 1)
        available = list(Seat.objects.filter(event=event).order_by("block", "row", "number"))
        attendees = list(Attendee.objects.filter(event=event, attendee_type="STUDENT"))
        for attendee, seat in zip(attendees, available):
            Allocation.objects.create(attendee=attendee, seat=seat)
        self.stdout.write(self.style.SUCCESS(
            f"Created event {event.id}, {count} students, {len(available)} seats, {min(count, len(available))} allocations. Demo pass tokens created."
        ))
