import io
import qrcode
from django.conf import settings
from django.core.mail import EmailMessage
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from .models import AdmissionPass, Allocation

def get_or_create_pass(attendee):
    obj, _ = AdmissionPass.objects.get_or_create(attendee=attendee)
    return obj

def build_admit_pdf(attendee):
    allocation = Allocation.objects.select_related("seat").get(attendee=attendee)
    admission_pass = get_or_create_pass(attendee)
    qr_url = f"{settings.PUBLIC_BASE_URL}/?pass={admission_pass.token}"
    qr_img = qrcode.make(qr_url)
    qr_buffer = io.BytesIO()
    qr_img.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)
    output = io.BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    pdf.setTitle(f"Admit Card - {attendee.name}")
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(48, 790, attendee.event.institution.upper())
    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(48, 755, attendee.event.name.upper())
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(48, 710, "CONVOCATION ADMIT CARD")
    pdf.setFont("Helvetica", 11)
    lines = [
        f"Name: {attendee.name}",
        f"Student ID / USN: {attendee.student_id or 'N/A'}",
        f"Department: {attendee.department or 'N/A'}",
        f"Course: {attendee.course or 'N/A'}",
        f"Attendee type: {attendee.get_attendee_type_display()}",
        f"Email: {attendee.email}",
        f"Accompanying parent count (student record): {attendee.parent_count}",
        f"Allocated seat: {allocation.seat.label}",
        f"Event date: {attendee.event.event_date or 'To be announced'}",
    ]
    y = 670
    for line in lines:
        pdf.drawString(55, y, line)
        y -= 27
    pdf.drawImage(ImageReader(qr_buffer), 385, 495, width=135, height=135)
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(55, 385, "Present this QR code at the entry gate. One successful check-in per pass.")
    pdf.drawString(55, 365, "The QR contains a random verification token, not your personal details.")
    pdf.showPage()
    pdf.save()
    output.seek(0)
    return output

def email_admit_card(attendee, recipient=None):
    recipient = recipient or attendee.email
    override = settings.TEST_EMAIL_OVERRIDE
    actual_recipient = override or recipient
    pdf = build_admit_pdf(attendee)
    message = EmailMessage(
        subject=f"{attendee.event.name} - Your admit card",
        body=f"Hello {attendee.name},\n\nPlease find your convocation admit card attached. Your seat is {attendee.allocation.seat.label}.\n",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[actual_recipient],
    )
    message.attach(f"admit_card_{attendee.id}.pdf", pdf.getvalue(), "application/pdf")
    message.send(fail_silently=False)
    return actual_recipient
