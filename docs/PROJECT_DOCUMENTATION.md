# Smart Campus Parking Management System - Complete Project Documentation

Prepared: 25 September 2026
Purpose: developer handover, project explanation and local operation guide.
Related evidence: TESTING_REPORT.txt, BUG_FIX_REPORT.txt and CODE_GUIDE.txt.

## 1. Project overview

Smart Campus Parking Management System is a Django parking reservation application with customer, staff and
administrator workspaces. Customers register vehicles and reserve spaces. Staff
create customer bookings and record gate movements. Administrators manage the
parking layout, accounts and reports. Booking slips are downloadable PDFs.

The application uses server-rendered Django templates, locally stored Bootstrap,
custom CSS and plain JavaScript. It does not require a separate frontend build.
The default database is the local db.sqlite3 file. Dates/times use IST
(Asia/Kolkata). No online payment processing is implemented.

## 2. Roles and permissions

USER / Customer:
- Self-register, sign in, manage own vehicles and create own reservations.
- View own history, booking details, PDFs and penalties.
- Cancel own BOOKED reservation; cannot cancel ACTIVE/COMPLETED bookings.
- View parking availability without seeing another customer's private history.

GUARD / Staff:
- Sign in through /login/ and view gate operations/arrival queues.
- Create ordinary customer accounts and book on their behalf.
- Type an active customer username and an existing/new vehicle number.
- View booking history/details/slips and record entry/exit.
- Cannot create staff accounts or access admin reports/layout management.
- Current penalty-page policy shows only their own associated penalties.

ADMIN / Application administrator:
- Sign in through /admin-login/; use site summaries, reports and management pages.
- Create customer and staff accounts; create zones and numbered spaces.
- Use staff booking/gate capabilities and see all penalties.

Django superusers are treated as ADMIN regardless of their Profile.role.
The /admin/ Django administration site additionally follows Django is_staff and
model-permission rules. An application ADMIN is not automatically a superuser
or a Django-admin user. Administrative direct model edits do not pass through
the portal booking service; use the portal for normal reservation/gate work.

## 3. Architecture and request flow

Browser -> project URLs -> parking URLs -> authentication/role checks -> view
-> Django form validation -> service/ORM -> SQLite -> template or JSON/PDF.

For a booking:
1. The view selects BookingForm for a customer or StaffBookingForm for staff.
2. The customer form limits vehicle choices to approved vehicles of that user.
3. Staff enter a username and a vehicle number; the username resolves to an
   active non-superuser customer. The vehicle dropdown is not present for staff.
4. booking.js requests /api/slots/ for the date/start/end window.
5. The UI removes obsolete choices while inputs are incomplete or a fetch fails.
6. create_booking locks the slot and validates the time, owner and conflicts.
7. An existing vehicle is reused only for its owner and only if approved; a new
   staff-entered number creates a vehicle for the specified customer.
8. The transaction saves a BOOKED reservation and redirects to its detail page.
9. The customer/staff can download a private PDF slip.

The browser preview is advisory. The server validates again on submission so a
stale browser page cannot bypass conflict rules. SQLite uses IMMEDIATE
transactions with a 20-second timeout to serialize writes in this setup.

## 4. Folder and file guide

manage.py                  Django command-line entry point.
requirements.txt           Runtime dependencies: Django, ReportLab, Unfold.
requirements-dev.txt       Runtime dependencies plus Playwright and pypdf.
README.md                  Quick start and common workflows.
db.sqlite3                 Local application records; not a source-code file.

parking_project/settings.py  Apps, middleware, templates, database, time, email.
parking_project/urls.py      Mount /admin/ and the parking app routes.
parking_project/wsgi.py      WSGI deployment entry point.
parking_project/asgi.py      ASGI deployment entry point.

parking/models.py           Database entities and relationships.
parking/forms.py            Input fields, normalization and form validation.
parking/services.py         Time/conflict checks, booking save, live statuses.
parking/views.py            HTTP page/API handlers, ownership checks, gate flow.
parking/dashboard.py        Role-specific counts, charts and private summaries.
parking/decorators.py       Login plus allowed-role enforcement.
parking/context_processors.py Shared page title and sidebar role labels.
parking/auth_views.py       Recovery email throttling and delivery handling.
parking/pdf.py              Private printable booking-slip generation.
parking/urls.py             URL names mapped to handlers.
parking/admin.py            Unfold model list/filter/edit configuration.
parking/apps.py             App initialization and signal registration.
parking/signals.py          Default profile creation for new users.
parking/migrations/         Versioned schema; initial migration creates models.
parking/management/commands/setup_parking.py  Repeatable starter layout setup.
parking/tests.py            Booking, permission, PDF, recovery, dashboard tests.
parking/test_audit.py       Additional audit regression tests.

See section 7 for each template and section 8 for CSS/JavaScript.

scripts/verify_ui.py         Real Chrome workflows on a temporary database.
scripts/verify_booking_ui.py Mocked API browser checks for availability errors.
scripts/verify_source.py     Parse all Python and compile all Django templates.
scripts/run_checks.py        Run seven checks and save logs/results as evidence.

.artifacts/ui/               Browser screenshots and sample-booking-slip.pdf.
.artifacts/audit/            Raw check logs, JSON results and source snapshot.
docs/                       Handover documentation and plain-text audit reports.

## 5. Database schema

Django User (framework model): username, password hash, names, email, active,
staff and superuser flags. Password validation/storage comes from Django.

Profile:
- user: one-to-one User; role: ADMIN/GUARD/USER (default USER).
- phone, department: optional contact data.
- New User records receive a profile through a post_save signal.

ParkingZone:
- name: unique, up to 50 characters; zone_type: category/description.
- total_slots property counts related spaces.

ParkingSlot:
- zone: foreign key to ParkingZone; slot_no: up to 30 characters.
- (zone, slot_no) is unique. status stores AVAILABLE/OCCUPIED/RESERVED.
- The portal derives actual availability from bookings, not this legacy flag.

Vehicle:
- user: owner; vehicle_no: unique, up to 30 characters.
- vehicle_type: CAR/BIKE/OTHER; model: optional label; approved: boolean.
- created_at: creation timestamp.
- Portal entry normalizes numbers to uppercase with whitespace removed.

Booking:
- user, vehicle and slot foreign keys; slot deletion is protected while linked.
- booking_date, from_time, to_time: one same-day reservation interval.
- status: BOOKED, ACTIVE, COMPLETED or CANCELLED; created_at timestamp.
- Interval overlaps and ownership are enforced by the portal service.

EntryExitLog:
- vehicle; optional booking and guard; entry_time and exit_time.
- status is INSIDE or EXITED. Logs track the physical visit.
- Deleting a linked booking/guard preserves the log with a null link.

Penalty:
- optional booking and vehicle; reason; nonnegative decimal amount.
- status PENDING or PAID; created_at timestamp.
- The portal creates late-exit charges; there is no online payment flow.

Notice:
- title, message, active flag and created_at timestamp.
- Up to three recent active notices appear on dashboards.

Relationship summary:
User 1--1 Profile
User 1--many Vehicle
User 1--many Booking
ParkingZone 1--many ParkingSlot
ParkingSlot 1--many Booking (at non-conflicting times)
Vehicle 1--many Booking / EntryExitLog / Penalty
Booking 1--many EntryExitLog / Penalty

## 6. Business rules and state transitions

Reservation transitions:
BOOKED -> ACTIVE at an authorized gate entry.
ACTIVE -> COMPLETED at checkout.
BOOKED -> CANCELLED through the cancellation POST action.

Time rules:
- Start must be in the future; end must be later on the same date.
- Overnight reservations are not supported.
- Overlap uses start < other end AND end > other start. Therefore an 11:00
  end followed by an 11:00 start is valid.
- A conflicting live booking for the slot, vehicle or customer is rejected.
- ACTIVE occupancy blocks a slot until checkout, even after scheduled departure.
- Expired BOOKED records remain BOOKED in history; they do not reserve the map
  outside their time window. There is no automatic expiry status/job.

Gate entry:
- Requires staff/admin access, an approved vehicle and an active owner.
- Requires a BOOKED reservation valid on the current date and time.
- Rejects duplicate entry and a still-occupied destination slot.
- Creates INSIDE log and changes booking to ACTIVE atomically.

Gate exit:
- Requires an INSIDE log. Sets exit time, changes log to EXITED and booking to
  COMPLETED, then releases the slot.
- Approval/account changes do not block checkout of a vehicle already inside.
- Late fee = INR 50 x ceil(seconds after scheduled departure / 3600).
- Example: 1 minute late = INR 50; 61 minutes late = INR 100.
- Repeating checkout without an active log does not create a second penalty.

Account eligibility:
- Customer directory and report customer totals exclude inactive accounts and
  superusers, consistent with dashboard counts.
- Staff may book only for an active, non-superuser account with USER profile.

## 7. Frontend templates

All templates live under templates/core/.
base.html: signed-in shell, vertical sidebar, header search, messages and logout.
auth_base.html: shared login/register/recovery shell.
auth_fields.html / form_fields.html: reusable field, error and help renderers.
icon.html: local SVG sprite reference.
login.html / admin_login.html: separate sign-in screens.
register.html: customer registration.
password_reset*.html: request, sent, token/new-password and completion screens.
password_reset_email.txt / password_reset_subject.txt: reset email content.
dashboard.html: select the role partial and show notices/update time.
dashboards/admin.html: totals, chart, occupancy, recent activity and shortcuts.
dashboards/staff.html: arrival queue, quick gate operations and live zones.
dashboards/customer.html: search, next/active booking and private history.
dashboards/zone_list.html / bookings_table.html: shared dashboard fragments.
book.html: validated form next to the selectable availability grid.
booking_detail.html: private reservation details, status and PDF/cancel actions.
bookings.html: searchable history, status filter and 20-record pagination.
slots.html: current map; refreshes existing slot statuses every 15 seconds.
vehicles.html: own-vehicle registration/list.
gate.html: gate entry/exit form and current INSIDE records.
people.html: account creation and eligible directory.
manage_parking.html: zone/space forms and layout listing.
reports.html: summary counts, zone data and recent penalties.
penalties.html: role-scoped penalty listing.

Templates escape variable output by default. POST forms carry CSRF tokens.
Role-based visibility in HTML is only a presentation convenience; backend role
checks enforce authorization even when someone requests a URL directly.

## 8. Styles and JavaScript

static/vendor/bootstrap.min.css and bootstrap.bundle.min.js:
Locally served third-party Bootstrap 5.3.3 assets; retain their license notices.

static/css/workspace.css:
Active application shell, typography, navigation, forms, tables, parking tiles,
booking tickets and responsive rules. At >=992px the fixed 260px sidebar uses a
column layout, with the brand above a vertically scrolling menu. On smaller
screens Bootstrap offcanvas controls the menu.

static/css/dashboard.css:
Role-specific charts, metric cards, arrival queue and customer search/pass.

static/css/auth.css:
Public authentication layouts, fields and mobile behavior.

static/css/style.css:
Legacy stylesheet retained for reference; not loaded by the current base/auth
layouts. Edit active stylesheets for visible changes.

static/js/booking.js:
Reads date/time input; clears obsolete options; fetches slot JSON; renders
available/occupied/reserved tiles with textContent; synchronizes selected tile
with slot field. A generation number ignores late responses from older requests.
Submission is disabled for incomplete inputs, failed requests or zero spaces.
A preferred slot from the map is restored only when a successful response
still includes it. Server validation remains the final authority.

static/js/auth.js:
Show/hide password text and update accessible labels/pressed state.

Inline scripts:
base.html marks the current navigation link active.
slots.html polls current statuses; added/deleted map structure needs a reload.
bookings/detail forms ask before cancellation.

## 9. Routes and HTTP behavior

/                             Redirect to login or dashboard.
/register/                    GET form, POST self-registration.
/login/                       GET/POST customer/staff sign-in.
/admin-login/                 GET/POST administrator sign-in.
/logout/                      Authenticated POST only.
/dashboard/                   Role-specific dashboard.
/vehicles/                    Authenticated own-vehicle GET/POST.
/book/                        Authenticated reservation GET/POST.
/bookings/                    Scoped history; q, status and page query filters.
/bookings/<pk>/               Authorized private booking detail.
/bookings/<pk>/slip.pdf        Authorized private PDF attachment.
/bookings/<pk>/cancel/         Authorized POST cancellation only.
/slots/                       Authenticated live occupancy map.
/api/slots/                   Authenticated JSON availability.
/gate/                        Staff/admin GET/POST gate operations.
/people/                      Staff/admin account creation/directory.
/manage-parking/              Admin-only zones/spaces GET/POST.
/reports/                     Admin-only summary page.
/reports/pdf/                 Admin-only PDF summary.
/penalties/                   Authenticated role/owner-scoped listing.
/forgot-password/             GET/POST recovery request.
/forgot-password/sent/        Generic confirmation.
/reset-password/<uid>/<token>/ Token validation and new-password form.
/reset-password/complete/    Completion screen.
/admin/                       Django/Unfold administration.

Slot API examples:
GET /api/slots/ -> current occupancy snapshot.
GET /api/slots/?booking_date=2099-01-01&from_time=10:00&to_time=11:00
-> JSON {"slots":[{"id":1,"slot":"Zone A-01","slot_no":"01",
"zone":"Zone A","status":"AVAILABLE"}]}.
Malformed/incomplete date/time windows return HTTP 400 and an error string.
Unauthenticated requests use Django's login redirect. Staff/admin-only pages
return HTTP 403 to authenticated unauthorized accounts. Private booking URLs
return HTTP 404 to an unrelated customer.

Search accepts vehicle/customer/slot text, PE-000001 and #PE-000001 references.
Customer history is scoped before applying search filters.

## 10. Windows setup and daily use

From the project directory, for a fresh environment:
    py -m venv .venv
    .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
    .venv\Scripts\python.exe manage.py migrate
    .venv\Scripts\python.exe manage.py createsuperuser
    .venv\Scripts\python.exe manage.py setup_parking
    .venv\Scripts\python.exe manage.py runserver

Open http://127.0.0.1:8000/ . setup_parking is optional and repeatable: it adds
Zone A and Zone B with 12 spaces each, and backfills missing profiles. It does
not create a shared/default administrator password or replace existing records.
If .venv already exists, use it instead of recreating it.

Customer demo:
Register -> add vehicle -> choose date/time -> select available space -> confirm
-> download slip -> view history -> cancel a BOOKED reservation if needed.

Staff demo:
Sign in -> create customer account if needed -> New booking -> type customer
username and vehicle number -> choose schedule/space -> confirm -> check in at
the booked time -> check out -> review any late-exit penalty via administrator.

Administrator demo:
Admin sign-in -> zones/spaces -> accounts -> dashboard -> booking/gate work ->
reports and PDF summary.

## 11. Email recovery and configuration

Without SMTP settings, reset emails print in the runserver terminal rather than
being delivered. Copy the complete reset link from that terminal to test it.

Supported environment variables:
EMAIL_HOST, EMAIL_PORT (default 587), EMAIL_HOST_USER, EMAIL_HOST_PASSWORD,
EMAIL_USE_SSL, EMAIL_USE_TLS, EMAIL_BACKEND and DEFAULT_FROM_EMAIL.
SMTP is selected automatically when EMAIL_HOST is set; otherwise console email
is used. EMAIL_BACKEND can override that choice. Timeout is 10 seconds.
Use the TLS/SSL combination required by the mail provider; do not enable both.
Reset links expire after 3600 seconds. Repeated requests for the same normalized
email are limited to once per minute via Django's cache. Unknown/inactive users
receive the same visible confirmation. Multiple production workers require a
shared cache if throttling must apply across all workers.

## 12. Tests and evidence

Run all checks:
    .venv\Scripts\python.exe scripts/run_checks.py

Run individual checks:
    .venv\Scripts\python.exe manage.py check
    .venv\Scripts\python.exe manage.py makemigrations --check --dry-run
    .venv\Scripts\python.exe -m pip check
    .venv\Scripts\python.exe scripts/verify_source.py
    .venv\Scripts\python.exe manage.py test parking --noinput --verbosity 2
    .venv\Scripts\python.exe scripts/verify_booking_ui.py
    .venv\Scripts\python.exe scripts/verify_ui.py

Browser scripts require Google Chrome on the machine. The full UI script uses
an isolated temporary SQLite database, a local temporary HTTP server and
in-memory email. The focused script mocks availability responses. Neither
writes test records to the real application database nor sends external email.
Results are in TESTING_REPORT.txt; detailed logs are in .artifacts/audit/.

## 13. Maintenance, backup and troubleshooting

Before schema/data maintenance, stop application writes and back up db.sqlite3
and any matching SQLite journal/WAL files using an appropriate consistent backup
process. Back up code/configuration separately; never include SMTP passwords in
shared source archives. Restore a database only deliberately, with the server
stopped, and verify it on a copy first.

When models change: create a new migration with makemigrations, review it, then
apply migrate. Do not rewrite an already-applied migration to change live data.
The audit changed no schema and required no new migration.

Blank sidebar: hard-refresh cached CSS and check the desktop column rule in
workspace.css. Use browser checks for containment, not just element visibility.
No availability: check complete date/time values, same-day end-after-start,
current ACTIVE occupancy and network/API errors. The backend may reject a slot
that became unavailable between preview and confirmation.
Unknown customer: enter the exact active customer username; admins/staff and
inactive accounts are not eligible targets of the staff booking form.
No reset email: local default is console delivery; for SMTP verify environment
variables and server logs. The screen intentionally does not expose delivery or
account-existence details.
Migration error: confirm the active interpreter/environment, then run check and
showmigrations. Do not delete the real database as a troubleshooting shortcut.
Missing browser: install/configure local Chrome before running browser checks.

## 14. Current limits and handover notes

This is configured for local development: DEBUG is enabled, hosts are local and
the checked-in SECRET_KEY is a development value. Before public deployment,
configure a private key, production hosts, DEBUG=False, HTTPS/session settings,
static-file serving and a suitable server. This audit did not deploy the app or
claim production readiness.

Not validated here: live SMTP delivery, public hosting, production load,
parallel real-client stress, non-Chrome browsers or physical gate hardware.
No payment gateway, notifications service, automatic booking expiry, vehicle
number jurisdiction validation, or overnight reservation support is included.
PDF slips use standard Helvetica; extended-script glyph support is limited.
Direct Django-admin data edits can bypass portal business workflows.

The audit reports only issues reproduced/reviewed and checks actually executed.
Passing checks is not a guarantee that no undiscovered defect exists.

## 15. Source comments and change locations

Backend files have module-purpose comments plus class/function responsibilities.
Service/dashboard/gate code also explains the important validation boundaries.
Templates state their role, explain POST/CSRF handling and script blocks.
First-party stylesheets have section and responsive-rule comments; CSS rules are
split onto readable lines while retaining their order. JavaScript comments
explain request races, stale options and accessible state. Third-party vendor
assets were not rewritten. CODE_GUIDE.txt offers a short Hinglish navigation guide.

## 16. Verified local versions

Python: 3.14.3
Platform: Windows-10-10.0.19045-SP0
Django: 6.1.1
reportlab: 5.0.1
django-unfold: 0.105.0
playwright: 1.63.0
pypdf: 6.19.0

These are the installed audit versions, not a guarantee of identical versions
from a future unpinned dependency installation. See requirements files.
