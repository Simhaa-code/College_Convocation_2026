# Convocation Event System (Django demo)

A runnable starter project for event registration, seat allocation, QR admit cards, email testing, gate check-in and a live event dashboard.

## Features included
- Django admin for event, attendees, seats, passes and attendance.
- Demo data command creates students, seats, unique QR tokens and seat allocations.
- Student admit card PDF with student details, seat and QR.
- Scanner page uses a phone/laptop camera and posts the token to the event's own backend.
- Server-side attendance is recorded once per admission pass; repeat scans return `ALREADY_CHECKED_IN`.
- Dashboard refreshes every 5 seconds and shows registered students, expected parent count, present/not checked in, occupied/unoccupied seats, recent scans.
- Optional test email override to route all test messages to a developer's own mailbox.

## Requirements
Python 3.10+ recommended. For local quick start, SQLite is used by default. PostgreSQL can be enabled in `.env`.

## Windows setup (VS Code terminal)
```powershell
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py makemigrations core
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --students 100 --seats 150 --email YOUR_EMAIL@example.com
python manage.py runserver
```
Open:
- Admin: http://127.0.0.1:8000/admin/
- Dashboard: http://127.0.0.1:8000/ (login required; use superuser)
- Scanner: http://127.0.0.1:8000/scanner/ (login required)
- Admit card PDF: open dashboard and click PDF for a student.

## Email testing
Default backend is the console backend. When you click Send, Django prints the email details in the terminal. For real mailbox testing:
1. Set `TEST_EMAIL_OVERRIDE=your-own-address@example.com` in `.env`.
2. Configure SMTP settings and `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`.
3. Restart the server.
4. Click Send beside a student. The seeded attendees can all have the same developer email address.
Never commit SMTP passwords or `.env`.

## Testing scanner
1. Sign in to the dashboard on a laptop.
2. Open `/scanner/` on a phone connected to the same network, or use the laptop camera.
3. If using another device, set `PUBLIC_BASE_URL` to the laptop's LAN URL and use the laptop IP to open the site. Allow firewall access.
4. Open a student's PDF admit card from the dashboard and scan its QR.
5. The scanner posts the token to `/api/scan/`; the database records attendance and dashboard updates within 5 seconds.
6. Scan the same pass again to see `ALREADY_CHECKED_IN`.

Camera access generally requires HTTPS on a phone, except localhost. For LAN/mobile testing, use a trusted HTTPS development tunnel or configure local HTTPS.

## PostgreSQL (optional)
Create a PostgreSQL database, then set in `.env`:
```
DB_ENGINE=postgres
DB_NAME=convocation_db
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
```
Then run migrations. Do not use SQLite for a multi-scanner production deployment.

## Important scope and production hardening
This is a runnable MVP/reference implementation, not a certified production deployment. Before a real event:
- Use PostgreSQL, HTTPS, secure SECRET_KEY, proper email provider and private object storage.
- Replace Django admin-only roles with institution/event scoped role permissions and scanner accounts.
- Add CSV upload UI, allocation preview/reallocation, parent attendee records and parent-specific passes if parents also need assigned seats/check-in.
- Implement token hashing/rotation, rate limiting, CSRF/session hardening, audit trails, backups, monitoring and load testing.
- Ensure scan API handles concurrent duplicate scans (unique DB constraint already provides the key protection).
- Add event-specific scanner authorization, offline sync, retention/privacy controls and recovery drills.
- The dashboard's `not_checked_in` is based on attendee records in the event; parent_count is displayed as an expected headcount, not individual parent pass records. For individual parent check-in and seats, create one Attendee row per parent and link it to the student.
- Run automated tests and load tests before accepting 24,000+ attendees.

## Demo dataset
`seed_demo` creates a demo event, student records, seats and allocations. Example:
`python manage.py seed_demo --students 12000 --seats 12500 --email yourmail@example.com`
For large data, use PostgreSQL and allow time for data generation.

## Core URLs
- `/admin/`
- `/`
- `/scanner/`
- `/api/dashboard/`
- `/api/attendees/`
- `/api/scan/`
- `/admit/<id>.pdf`
- `/api/email-test/`
