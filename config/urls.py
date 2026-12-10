from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from core import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.dashboard, name="dashboard"),
    path("scanner/", views.scanner, name="scanner"),
    path("api/dashboard/", views.dashboard_api, name="dashboard_api"),
    path("api/scan/", views.scan_api, name="scan_api"),
    path("api/attendees/", views.attendees_api, name="attendees_api"),
    path("admit/<int:attendee_id>.pdf", views.admit_card_pdf, name="admit_pdf"),
    path("api/email-test/", views.email_test, name="email_test"),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
