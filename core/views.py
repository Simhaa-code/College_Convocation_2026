import json
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.http import JsonResponse, HttpResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.http import require_POST, require_GET
from django.views.decorators.csrf import csrf_protect
from django.conf import settings
from .models import Event, Attendee, Seat, Allocation, AdmissionPass, Attendance
from .services import build_admit_pdf, email_admit_card

def current_event():
    return Event.objects.order_by("-id").first()

@login_required
def dashboard(request):
    event = current_event()
    if not request.user.is_staff:
        return HttpResponse("Staff access required.", status=403)
    return render(request, "dashboard.html", {"event": event})

@login_required
def scanner(request):
    if not request.user.is_staff:
        return HttpResponse("Staff access required.", status=403)
    return render(request, "scanner.html")

@login_required
@require_GET
def dashboard_api(request):
    if not request.user.is_staff:
        return JsonResponse({"error": "forbidden"}, status=403)
    event = current_event()
    if not event:
        return JsonResponse({"error": "No event. Create one in Django admin."}, status=404)
    students = Attendee.objects.filter(event=event, attendee_type="STUDENT")
    all_people = Attendee.objects.filter(event=event)
    present = Attendance.objects.filter(admission_pass__attendee__event=event).count()
    total_seats = Seat.objects.filter(event=event, is_active=True).count()
    occupied = Allocation.objects.filter(attendee__event=event).count()
    parent_total = students.aggregate(total=Count("id"))["total"]
    parent_count = sum(students.values_list("parent_count", flat=True))
    return JsonResponse({
        "event": event.name,
        "total_students": students.count(),
        "total_attendees_registered": all_people.count(),
        "parents_expected": parent_count,
        "expected_people_including_parents": students.count() + parent_count,
        "present": present,
        "not_checked_in": max(all_people.count() - present, 0),
        "total_seats": total_seats,
        "occupied_seats": occupied,
        "unoccupied_seats": max(total_seats - occupied, 0),
        "attendance_percent": round((present / all_people.count()) * 100, 1) if all_people.exists() else 0,
        "recent_scans": list(Attendance.objects.filter(admission_pass__attendee__event=event).select_related("admission_pass__attendee").order_by("-checked_in_at")[:12].values("checked_in_at", "gate", "admission_pass__attendee__name", "admission_pass__attendee__student_id")),
    })

@login_required
@csrf_protect
@require_POST
def scan_api(request):
    if not request.user.is_staff:
        return JsonResponse({"status": "FORBIDDEN", "message": "Staff access required"}, status=403)
    try:
        data = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"status": "INVALID", "message": "Invalid JSON"}, status=400)
    token = str(data.get("token", "")).strip()
    gate = str(data.get("gate", "MAIN"))[:40]
    if not token:
        return JsonResponse({"status": "INVALID", "message": "No token supplied"}, status=400)
    try:
        admission_pass = AdmissionPass.objects.select_related("attendee", "attendee__event").get(token=token, active=True)
    except AdmissionPass.DoesNotExist:
        return JsonResponse({"status": "INVALID", "message": "Unknown or revoked pass"}, status=404)
    attendee = admission_pass.attendee
    if not attendee.event.is_checkin_open:
        return JsonResponse({"status": "CLOSED", "message": "Check-in is closed for this event"}, status=403)
    try:
        with transaction.atomic():
            Attendance.objects.create(admission_pass=admission_pass, gate=gate, scanner_user=request.user.get_username())
    except IntegrityError:
        return JsonResponse({
            "status": "ALREADY_CHECKED_IN",
            "message": "This pass has already been checked in",
            "attendee": attendee.name,
            "student_id": attendee.student_id,
        }, status=409)
    seat = getattr(attendee, "allocation", None)
    return JsonResponse({
        "status": "PRESENT",
        "message": "Attendance recorded successfully",
        "attendee": attendee.name,
        "student_id": attendee.student_id,
        "department": attendee.department,
        "attendee_type": attendee.get_attendee_type_display(),
        "seat": seat.seat.label if seat else "NOT ALLOCATED",
        "gate": gate,
    })

@login_required
@require_GET
def attendees_api(request):
    if not request.user.is_staff:
        return JsonResponse({"error": "forbidden"}, status=403)
    event = current_event()
    if not event:
        return JsonResponse({"attendees": []})
    qs = Attendee.objects.filter(event=event).select_related("allocation__seat")
    result = []
    for a in qs[:500]:
        try: seat = a.allocation.seat.label
        except Allocation.DoesNotExist: seat = "NOT ALLOCATED"
        try: present = Attendance.objects.filter(admission_pass__attendee=a).exists()
        except Exception: present = False
        result.append({
    "id": a.id,
    "name": a.name,
    "student_id": a.student_id,
    "type": a.attendee_type,
    "department": a.department,
    "email": a.email,
    "parent_count": a.parent_count,
    "seat": seat,
    "attendance": "PRESENT" if present else "NOT PRESENT"
})
    return JsonResponse({"attendees": result, "limited_to": 500})

@login_required
def admit_card_pdf(request, attendee_id):
    if not request.user.is_staff:
        return HttpResponse("Staff access required.", status=403)
    attendee = get_object_or_404(Attendee, pk=attendee_id)
    try:
        pdf = build_admit_pdf(attendee)
    except Allocation.DoesNotExist:
        return HttpResponse("No seat allocation exists for this attendee.", status=409)
    response = HttpResponse(pdf.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'inline; filename="admit_card_{attendee.id}.pdf"'
    return response

@login_required
@require_POST
def email_test(request):
    if not request.user.is_staff:
        return JsonResponse({"error": "forbidden"}, status=403)
    try:
        data = json.loads(request.body or "{}")
        attendee = get_object_or_404(Attendee, pk=int(data.get("attendee_id")))
        destination = email_admit_card(attendee)
        return JsonResponse({"sent": True, "destination": destination, "note": "If console email is configured, inspect the runserver terminal."})
    except Exception as exc:
        return JsonResponse({"sent": False, "error": str(exc)}, status=400)
