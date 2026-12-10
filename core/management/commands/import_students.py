
import csv

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.models import Event, Attendee, Seat, Allocation
from core.services import get_or_create_pass


class Command(BaseCommand):
    help = "Import students from CSV and allocate auditorium seats"

    def add_arguments(self, parser):
        parser.add_argument("--file", required=True)
        parser.add_argument(
            "--event",
            default="College Convocation 2026"
        )
        parser.add_argument(
            "--institution",
            default="ABC Engineering College"
        )

    @transaction.atomic
    def handle(self, *args, **options):

        file_path = options["file"]

        try:
            csv_file = open(
                file_path,
                "r",
                encoding="utf-8-sig",
                newline=""
            )
        except OSError as exc:
            raise CommandError(str(exc))

        event, _ = Event.objects.get_or_create(
            name=options["event"],
            defaults={
                "institution": options["institution"]
            }
        )

        imported = 0
        skipped = 0

        with csv_file:
            reader = csv.DictReader(csv_file)

            required = {
                "name", "student_id", "department",
                "course", "email", "parent_count"
            }

            if not reader.fieldnames or not required.issubset(
                set(reader.fieldnames)
            ):
                raise CommandError(
                    f"CSV must contain columns: {sorted(required)}"
                )

            for row in reader:
                student_id = row["student_id"].strip()

                if not student_id:
                    skipped += 1
                    continue

                try:
                    parents = int(row["parent_count"])
                    if parents < 0:
                        raise ValueError
                except ValueError:
                    raise CommandError(
                        f"Invalid parent_count for {student_id}"
                    )

                attendee, created = Attendee.objects.get_or_create(
                    event=event,
                    student_id=student_id,
                    defaults={
                        "attendee_type": "STUDENT",
                        "name": row["name"].strip(),
                        "department": row["department"].strip(),
                        "course": row["course"].strip(),
                        "email": row["email"].strip(),
                        "parent_count": parents,
                    }
                )

                if not created:
                    skipped += 1
                    continue

                get_or_create_pass(attendee)
                imported += 1

        # Allocate seats to students without existing allocations.
        unallocated = list(
            Attendee.objects.filter(
                event=event,
                attendee_type="STUDENT",
                allocation__isnull=True
            ).order_by("student_id")
        )

        for attendee in unallocated:

            seat = Seat.objects.filter(
                event=event,
                is_active=True,
                allocation__isnull=True
            ).order_by(
                "block", "row", "number"
            ).first()

            if seat is None:
                seat_index = Seat.objects.filter(
                    event=event
                ).count()

                block = chr(65 + seat_index // 60)
                within = seat_index % 60

                seat = Seat.objects.create(
                    event=event,
                    block=block,
                    row=(within // 10) + 1,
                    number=(within % 10) + 1
                )

            Allocation.objects.create(
                attendee=attendee,
                seat=seat
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Event: {event.name}\n"
                f"New students imported: {imported}\n"
                f"Duplicate/empty records skipped: {skipped}\n"
                f"Seats allocated successfully."
            )
        )
