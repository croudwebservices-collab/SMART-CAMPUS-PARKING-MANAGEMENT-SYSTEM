# Smart Campus Parking - Setup aur User Guide

## Table of contents

1. [First-time installation](#first-time-installation)
2. [Daily run aur environment](#daily-run-aur-environment)
3. [Users aur passwords](#users-aur-passwords)
4. [Migrations aur database](#migrations-aur-database)
5. [Installed Python packages](#installed-python-packages)
6. [Sabhi pages aur access](#sabhi-pages-aur-access)
7. [Booking, gate aur penalty ka use](#booking-gate-aur-penalty-ka-use)
8. [Workflows](#workflows)
9. [Booking rules](#booking-rules)
10. [Validation](#validation)
11. [Forgot password](#forgot-password)
12. [Walk-in bookings and deletion](#walk-in-bookings-and-deletion)

## First-time installation

Local environment mein Python **3.14.3** use ho raha hai. Python install karte waqt **Add Python to PATH** select karein. Database SQLite hai; alag database server ki zarurat nahi.

Windows PowerShell mein project folder kholein aur ye commands ek-ek karke chalayein. Apne computer par folder location alag ho to `cd` ka path badlein. Agar `.venv` pehle se bana hai to use dobara banane ki zarurat nahi.

```powershell
cd "C:\Users\Mohit\Desktop\project\parking_project"
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py setup_parking
python manage.py runserver
```

Browser mein **http://127.0.0.1:8000/** kholein. Admin login: **http://127.0.0.1:8000/admin-login/**.
`createsuperuser` mein username, email aur password dein. Password type karte waqt terminal mein characters dikhai nahi denge.
`setup_parking` optional hai: Zone A / Zone B mein 12-12 sample spaces banata hai; existing records aur passwords replace nahi karta.

Agar PowerShell activation block kare, activation ke bina environment ka Python chalayein:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

CMD mein activation command:

```bat
.venv\Scripts\activate.bat
```

## Daily run aur environment

Har naye terminal mein project folder kholkar:

```powershell
.\.venv\Scripts\Activate.ps1
python manage.py runserver
```

Server rokne ke liye **Ctrl+C**, environment band karne ke liye:

```powershell
deactivate
```

Port 8000 busy ho to `python manage.py runserver 8001` chalayein aur http://127.0.0.1:8001/ kholein.

## Users aur passwords

| Account | Kaise banayein | Login |
| --- | --- | --- |
| Admin | `python manage.py createsuperuser` | `/admin-login/` |
| Staff | Admin dashboard > People > create account > Staff role | `/login/` |
| Customer | `/register/` ya admin/staff ke People page se | `/login/` |
| Walk-in customer | New booking mein customer ka naam aur vehicle number dein | Booking ke liye customer login banana zaroori nahi |

Django mein default `createuser` command nahi hai. Admin ke liye `createsuperuser` aur staff/customer ke liye upar diya page use karein.
Existing account ka password terminal se badalne ke liye:

```powershell
python manage.py changepassword YOUR_USERNAME
```

Walk-in record ka login password nahi hota. Existing registered vehicle ke liye uske owner ka username ya poora naam use karein.

## Migrations aur database

Nayi installation ya project update ke baad existing migrations apply karein:

```powershell
python manage.py showmigrations
python manage.py migrate
```

Sirf models/database structure mein code change karne par migration file banayein, phir apply karein:

```powershell
python manage.py makemigrations parking
python manage.py migrate
python manage.py check
```

Latest timing change ke liye nayi migration nahi chahiye. Database `db.sqlite3` mein hai.
Backup lene se pehle runserver ko Ctrl+C se band karein:

```powershell
Copy-Item -LiteralPath .\db.sqlite3 -Destination .\db.backup.sqlite3
```

Backup filename pehle se ho to naya filename use karein.

## Installed Python packages

App ke direct packages `requirements.txt` mein hain: **Django**, **reportlab**, **django-unfold**.
Browser/PDF tests ke packages `requirements-dev.txt` mein hain: **playwright**, **pypdf**; ye app packages bhi install karta hai.

```powershell
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
python -m pip list
python -m pip check
```

Current `.venv` ka exact snapshot `requirements-installed.txt` mein diya hai. Same versions install karne ka alternative:

```powershell
python -m pip install -r requirements-installed.txt
```

Neeche direct aur automatically installed dependencies dono diye hain. Pip version **25.3** tha; pip ko separately upgrade kiya ja sakta hai.

| Package | Installed version |
| --- | --- |
| asgiref | 3.12.1 |
| charset-normalizer | 3.5.1 |
| Django | 6.1.1 |
| django-unfold | 0.105.0 |
| greenlet | 3.5.6 |
| pillow | 12.3.0 |
| playwright | 1.63.0 |
| pyee | 13.0.1 |
| pypdf | 6.19.0 |
| reportlab | 5.0.1 |
| sqlparse | 0.6.0 |
| typing_extensions | 4.16.0 |
| tzdata | 2026.3 |

Optional document/video tools application chalane ke liye required nahi hain. Existing scripts ke liye local tool folders mein install karein:

```powershell
python -m pip install --target .artifacts/compact_report/tools python-docx pymupdf
python -m pip install --target .artifacts/tutorial_tools imageio-ffmpeg
python -m playwright install ffmpeg
```

Browser verification / tutorial recording scripts ko installed **Google Chrome** chahiye. Word export/finalization scripts ko **Microsoft Word** bhi chahiye.

## Sabhi pages aur access

Base URL: `http://127.0.0.1:8000`. `<id>` ki jagah actual booking ID hoti hai; action URLs buttons ke through use karein.

| Page / URL | Kaam | Access |
| --- | --- | --- |
| `/` | Home | Sabhi |
| `/register/` | Customer signup | Public |
| `/login/` | Customer/staff sign in | Public |
| `/admin-login/` | Admin sign in | Public |
| `/dashboard/` | Role ke hisab se dashboard | Logged-in users |
| `/slots/` | Parking map / live availability | Logged-in users |
| `/api/slots/` | Availability JSON used by booking page | Logged-in users |
| `/vehicles/` | Vehicle registration / list | Logged-in users |
| `/book/` | Date/time aur slot booking | Logged-in users |
| `/bookings/` | Own bookings / All bookings | Customer own; admin/staff all |
| `/bookings/<id>/` | Booking detail | Owner / admin / staff |
| `/bookings/<id>/slip.pdf` | PDF slip | Owner / admin / staff |
| `/bookings/<id>/cancel/` | Cancel button, POST | Owner / admin / staff |
| `/bookings/<id>/delete/` | Delete button, POST | Admin / staff |
| `/people/` | Customer/staff accounts | Admin / staff; staff creates customers only |
| `/manage-parking/` | Zones aur parking spaces | Admin |
| `/gate/` | Check-in / checkout | Admin / staff |
| `/penalties/` | View/add penalty; admin marks paid | Customer own; admin/staff manage |
| `/reports/` | Reports | Admin |
| `/reports/pdf/` | Download report PDF | Admin |
| `/forgot-password/` | Password reset request | Public |
| `/forgot-password/sent/` | Reset request confirmation | Public |
| `/reset-password/<uidb64>/<token>/` | Set new password | Valid reset link |
| `/reset-password/complete/` | Password reset completed | Public |
| `/logout/` | Logout button, POST | Logged-in users |
| `/admin/` | Django administration | Authorized Django staff/superuser |

## Booking, gate aur penalty ka use

1. Admin/staff **New booking** kholein; customer ka naam/username, vehicle number aur vehicle type dein. Customer apne account se apni registered vehicle choose kare.
2. Booking date, **From time** aur **To time** apni marzi se badlein. One-hour duration sirf initial suggestion hai. 15 minutes, 2 hours, 5 hours jaise durations allowed hain. Aaj ka pehle ka start time bhi choose kar sakte hain. To time usi din From time se baad hona chahiye.
3. **Slot** dropdown ya available space choose karke **Confirm booking** karein. Duplicate/overlapping reservations aur occupied slots reject honge.
4. Admin/staff **Check-in / Check-out** mein vehicle number dein aur **Check in vehicle** dabayein. Booking wale din kisi bhi time entry ho sakti hai; From/To window ka wait zaroori nahi. Slot free aur pending booking honi chahiye.
5. Wapas jaate waqt **Check out vehicle** dabayein. Entry/exit ki actual current time automatically record hoti hai. To time ke baad checkout par INR 50 per started hour penalty lagti hai. Example: 12:00 To time aur 12:10 checkout = INR 50.
6. Manual penalty ke liye **Penalties** mein vehicle, reason aur amount enter karein. Payment receive hone par admin **Mark paid** kare; app mein online payment gateway nahi hai.
7. **All bookings > Delete** se admin/staff reservation remove kar sakte hain. Inside vehicle ko pehle checkout karein. Penalty aur gate history retain hoti hai.

Hindi/Hinglish caption tutorials: `tutorials/START_HERE.html`. Videos pehle record hue the; latest flexible timing aur walk-in behavior ke liye is README ko follow karein.

---

## Start on Windows

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe manage.py migrate
.venv\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/ . An existing administrator can use `/admin-login/`.
For a new installation, create the administrator:

```powershell
.venv\Scripts\python.exe manage.py createsuperuser
```

Optional initial parking layout (two zones with 12 slots each, safe to run again):

```powershell
.venv\Scripts\python.exe manage.py setup_parking
```

## Workflows

- **Admin:** sign in at `/admin-login/`. See occupancy and bookings, create zones and slots, create staff/customer accounts, make bookings, manage gate arrivals and download PDF reports. Staff accounts use the internal `GUARD` role. Application admins do not need Django superuser privileges.
- **Staff:** sign in at `/login/`. Under New booking, enter a walk-in customer name or an existing customer username; creating a login account is optional. Enter an existing or new vehicle number. Choose date/time and an available space. Check-in / Check-out records vehicle movements.
- **Customer:** create an account at `/register/`, add a vehicle, choose date/time and click a free space to book. View personal booking history and cancel a reservation before check-in.

A staff-created account can also sign in and manage its own bookings. Staff should share credentials directly with the account owner; password recovery uses the email address associated with the account.

## Booking rules

- All displayed/input times use Asia/Kolkata (IST). Choose any start time today or on a future date, with a later end time on the same day. The suggested one-hour duration is editable, not a limit. Past dates and overnight intervals are not supported.
- Reservations may share a space at non-overlapping times. Adjacent reservations are allowed.
- Overlapping reservations for a slot or customer are rejected. Vehicle ownership is validated server-side.
- Active vehicles block their slot until checkout, including overdue vehicles. Staff must resolve an overdue occupancy before the next arrival.
- The parking map shows current occupancy and refreshes every 15 seconds. The booking page checks the selected date/time. Availability is checked again inside an atomic transaction when confirming.
- SQLite uses IMMEDIATE transactions to serialize booking writes. Slot status shown in the portal is derived from bookings rather than the legacy status column.
- Gate entry is allowed at any time on the booking date for a pending booking if its slot is free, including before From time or after To time. If a vehicle has multiple pending bookings today, the current time window is preferred; otherwise the earliest From time is used. Actual entry/exit timestamps are recorded automatically. Checkout remains available after midnight. Late checkout generates a penalty of INR 50 per started hour after the selected To time, including late arrivals.
- Cancellation and logout require POST and CSRF protection. Customers only see/cancel their own bookings. Staff cannot create privileged accounts.

## Validation

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe manage.py check
.venv\Scripts\python.exe manage.py test parking
```

The regression tests cover role access, registration, ownership, booking conflicts, adjacent bookings, availability, cancellation, staff bookings, page rendering, CSRF and gate movements.

## Local development

The project is configured for local development, with DEBUG enabled and local hosts allowed. Configure a private SECRET_KEY, DEBUG=False, HTTPS, allowed hosts and static-file serving before hosting publicly. Bootstrap styles and SVG icons are served locally, so the design works without an internet connection. Online payments are not included. Configure SMTP below to send recovery emails to real inboxes.

## PDF booking slips

Every successful booking opens a confirmation page. Use **Download PDF slip** there, or **PDF slip** in the booking history. Clicking a booking reference reopens its details.

The PDF contains the booking reference/barcode, customer, vehicle, zone, slot, date, arrival/departure time (IST), and current status. It is a booking record, not a payment receipt. Cancelled and completed reservations are labeled accordingly. Customers can download only their own slips; staff and admins can download slips for customer bookings. PDFs are generated on request and are not stored publicly.

## Forgot password

Use **Forgot password?** on either login portal. Enter the registered email address, open the link, choose a new password, then sign in. Links expire after one hour and become invalid after use. Unknown and inactive accounts receive the same confirmation screen without an email. Repeated requests for the same address are limited to once per minute using Django's configured cache; configure a shared cache when deploying multiple worker processes.

### Local testing

Without SMTP configuration, Django prints the reset email and link to the terminal running `manage.py runserver`. Copy that link into your browser. This does not deliver mail to an inbox.

### Actual email delivery

Configure these environment variables in the terminal/service that starts Django. Get the SMTP host, username, and application password from your email provider. Never put real credentials into source files.

```powershell
$env:EMAIL_HOST = "your-provider-smtp-host"
$env:EMAIL_PORT = "587"
$env:EMAIL_HOST_USER = "your-sender@example.com"
$env:EMAIL_HOST_PASSWORD = "your-provider-app-password"
$env:DEFAULT_FROM_EMAIL = "Smart Campus Parking Management System <your-sender@example.com>"
$env:EMAIL_USE_TLS = "true"
$env:EMAIL_USE_SSL = "false"
.venv\Scripts\python.exe manage.py runserver
```

For implicit SSL, use your provider's SSL port (often 465), set EMAIL_USE_SSL=true and EMAIL_USE_TLS=false. EMAIL_BACKEND can explicitly override the automatic SMTP/console backend selection. Email transport has a 10-second timeout; delivery failures are logged without exposing whether an account exists.

## Browser verification

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe scripts/verify_ui.py
```

Requires a locally installed Google Chrome. The script creates an isolated temporary database and verifies desktop/mobile layouts, show/hide password, emailed password-reset links, login with the new password, customer booking, role dashboards, navigation and PDF downloads. It saves screenshots and a sample PDF under `.artifacts/ui/`. It does not change your real database or send external email.

The Bootstrap 5.3.3 stylesheet in `static/vendor/` is distributed under its included MIT license notice.

## Role-specific dashboards

- **Admin:** total/available/occupied spaces, today's reservations, a seven-day booking chart, current occupancy breakdown, zone capacity, recent bookings, and management shortcuts. Customer counts exclude superusers.
- **Staff:** customer booking shortcuts, today's expected arrivals, gate movement totals, an arrival queue, direct check-in/check-out form, available-space links, and recent gate activity.
- **Customer:** date/time parking search, next or currently active reservation, direct PDF slip download, personal booking/vehicle counts, zone availability and private booking history.

All counts, chart bars and availability are calculated from the database. Availability is a snapshot with a displayed update time and refresh link. The seven-day chart counts reservations by parking date, including cancelled reservations. Occupancy includes active vehicles until checkout; current-time reservations are shown separately.

The customer dashboard hands the chosen date and time to the booking form; confirmation still revalidates availability. All role dashboards are checked at 1440px, 900px and 390px widths by `scripts/verify_ui.py`. Preview screenshots use temporary sample data and are stored under `.artifacts/ui/`.

## Documentation and audit reports

See `docs/PROJECT_DOCUMENTATION.md` (also available as TXT and DOCX), `docs/TESTING_REPORT.txt`, `docs/BUG_FIX_REPORT.txt`, and `docs/CODE_GUIDE.txt`.

Run all documented checks and save raw evidence:

```powershell
.venv\Scripts\python.exe scripts/run_checks.py
```

Logs are saved under `.artifacts/audit/`; browser screenshots and a sample slip are under `.artifacts/ui/`.


## Walk-in bookings and deletion

- Admin/staff: open **New booking**, enter the customer's name and vehicle number,
  select date/time and an available slot, then confirm. No customer login setup is required.
- Existing customers can still be selected by username. For an already registered
  vehicle, enter its owner's username or full name; ownership is not reassigned.
- Walk-in bookings appear under the entered name on the dashboard, booking list and PDF.
  The internal visitor record has no usable login password.
- Admin/staff can use **All bookings > Delete** and confirm to remove a reservation.
  Active/inside visits must be checked out first. Vehicles, penalties and gate logs are retained.
- Customers can cancel their own BOOKED reservations; permanent deletion is staff-only.
