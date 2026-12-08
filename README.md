# NoorQuran Academy — Django Backend

Complete Django REST + Channels backend for NoorQuran. It runs locally with
**no Docker** (SQLite + in-memory channels) and deploys to **Vercel from GitHub**
using hosted PostgreSQL and hosted Redis.

- REST API: `/api/`
- Admin: `/admin/`
- WebSockets: `/ws/class/<room>/` and `/ws/notifs/`

---

## 1. Local development (no Docker, no services)

Python 3.10+ (3.12 recommended).

Copy `.env.example` to `.env` if you need to override local settings. Django
loads `.env` automatically; real environment variables still take precedence.

```bash
cd noorquran-django-backend-local
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open **http://127.0.0.1:8000/api/content/** and **/admin/**. The database is
`db.sqlite3` in this folder; channels use a local in-memory layer, so no Redis
is needed. This is why the earlier Docker setup is gone: nothing to install.

## Landing-page editor

The LandingPage admin uses a self-hosted CKEditor 5 build for its `body` field
only. This application is licensed under GPL-2.0-or-later; see `COPYING.GPL`
and `THIRD_PARTY_NOTICES.md`. The editor supports rich text, HTML source
editing, and plain-text paste. Public rendering still passes page bodies
through the frontend Worker's HTML allow-list sanitizer.

The generated editor assets are committed under `academy/static/academy/`.
After changing `academy/ckeditor/editor.js` or `editor.css`, rebuild them with:

```bash
npm ci
npm run build:ckeditor
```

The LandingPage changelist also includes **Import JSON**. Paste one object or a
list of objects with `title`, `slug`, `tagline`, `body`, `meta_title`,
`meta_description`, `keywords` (an array), `image_base64` (an image data URL)
or `image_url` (HTTPS), and `is_published`. Leave `slug` blank to derive it
from the title. Existing slugs are updated; new collisions receive numeric
suffixes. The import screen previews changes before confirmation and lets an
admin preserve JSON publication values or force all imported pages published
or unpublished. Base64 images are uploaded to Cloudinary; a failed image upload
does not prevent the page from being saved. Publish and Unpublish are also
available as changelist actions.

No LandingPage records or database schema changes are required.

---

## 2. Deploy to Vercel with GitHub

Vercel supports Django natively: it detects `manage.py`, reads
`ASGI_APPLICATION` from `config/settings.py`, loads `config/asgi.py`, runs
`collectstatic`, and serves the app as a Fluid Vercel Function. WebSockets via
Django Channels are supported too. `vercel.json` explicitly selects the
`django` framework preset, enables Fluid compute, runs `build.py` (migrations),
sets a 300s function duration, and registers the daily cron safety net.

### 2.1 Push this folder to GitHub

The project already lives at
<https://github.com/quranmoallim1/backend>. To publish further changes:

```bash
git add .
git commit -m "Describe the change"
git push origin main
```

`.gitignore` already excludes `db.sqlite3`, `.env*`, `__pycache__`,
`staticfiles` and `.vercel`.

### 2.2 Create the hosted services

- **Database:** Vercel Postgres (Neon), Supabase, or any PostgreSQL host. Copy
  its connection string into `DATABASE_URL`.
- **Redis:** Vercel Marketplace Redis or Upstash. Copy its `rediss://...` URL
  into `REDIS_URL`. This is required for classroom/chat broadcasts to reach all
  Vercel Function instances (the in-memory layer only works for one process).

No Docker, servers or containers are involved — these are managed services.

### 2.3 Import into Vercel

1. Vercel dashboard → **Add New… → Project** → import the GitHub repo.
2. Framework preset: **Django**. Root directory: `.`. The `"framework":
   "django"` entry in `vercel.json` overrides the dashboard preset, so an
   existing project stuck on **Other** also builds correctly.
3. Add these **Environment Variables** (at least for Production, ideally also
   Preview):

| Variable | Value |
|----------|-------|
| `DJANGO_SECRET_KEY` | Long random string (generate one) |
| `DJANGO_DEBUG` | `0` |
| `DJANGO_ALLOWED_HOSTS` | `your-project.vercel.app,your-custom-domain.com` |
| `FRONTEND_ORIGIN` | Your Cloudflare Worker origin, e.g. `https://quranmoallim-frontend.YOUR-SUBDOMAIN.workers.dev` |
| `CORS_ALLOWED_ORIGINS` | Extra frontend origins, comma-separated (optional) |
| `DATABASE_URL` | PostgreSQL connection string from step 2.2 |
| `REDIS_URL` | `rediss://...` connection string from step 2.2 |
| `BREVO_API_KEY` | Brevo API key with sending permission (password reset email) |
| `BREVO_SENDER_EMAIL` | The single sender address you verified in Brevo |
| `BREVO_SENDER_NAME` | Optional display name, default `Quran Moallim` |
| `CRON_SECRET` | Random secret used to authenticate the automatic class start/end cron |
| `CLOUDINARY_URL` | Optional `cloudinary://API_KEY:API_SECRET@CLOUD_NAME`; enables hosted logo, profile and course image uploads |

`NOORQURAN_DB_PATH` is only for local development and is ignored on Vercel.
The admin and application require the hosted `DATABASE_URL`; configure it in
Vercel and redeploy if `/admin/login/` reports a database connection error.

The default frontend origin is built into `settings.py`. On Vercel,
`https://[a-z0-9-]+.workers.dev` and `https://[a-z0-9-]+.pages.dev` are also
allowed for Cloudflare preview deployments. Set `FRONTEND_ORIGIN` to the exact
production Worker origin (required if you use a custom domain), or
`CORS_ALLOWED_ORIGINS` to add more origins.

`CSRF_TRUSTED_ORIGINS` is deliberately exact (frontend, backend, preview and
anything you add in the equally named env var). Wildcards are **not** used:
CSRF protects session/admin forms, and token-authenticated API calls do not need
it. Add extra exact origins with `CSRF_TRUSTED_ORIGINS` if you add a domain.

4. **Deploy.** `build.py` applies migrations to the hosted database during the
   build. Static admin files are collected by Vercel automatically. Avoid
   triggering two deployments at once (migrations are not serialised).

**Deployment Protection must be off.** In Vercel → Project → Settings →
Deployment Protection, disable **Vercel Authentication** for Production (or
choose "Standard Protection" and exclude this project). Otherwise every API,
WebSocket handshake and cron request receives Vercel's HTML login page instead
of the Django response. Verify with:

```bash
curl -i https://your-project.vercel.app/api/content/
```

The first line should be `HTTP/2 200` with `content-type: application/json`;
if it is `text/html`, protection is still on.

### 2.4 Finish setup

Create the first admin on the hosted database:

```bash
vercel env pull          # writes .env.local (git-ignored)
# Export those variables into your shell, then:
python manage.py createsuperuser
```

Anonymous signup was removed; logins are created by the admin. Teachers submit
an application which the admin approves from Admin → Requests.

Set your frontend config to the Vercel URL:

```js
window.NQ_API_BASE = "https://your-project.vercel.app";
window.NQ_WS_BASE  = "wss://your-project.vercel.app";
```

### 2.4b Password-reset email (Brevo free tier)

The reset code is no longer returned in the API response or printed in logs —
it is emailed to the account address. Brevo's free plan is enough (300 emails/day,
no credit card) and works from Vercel because it uses HTTPS, not SMTP ports.

1. Create a free account at <https://www.brevo.com>.
2. In Brevo, add a **sender** (Settings → Senders & domains → Add a sender) and
   verify it from your inbox. A normal Gmail address works; you do **not** need
   to own a domain or set up DNS.
3. Generate an API key (profile menu → SMTP & API → API Keys → Generate a new
   API key) with sending permission. Treat it like a password.
4. Add these Vercel environment variables and redeploy:

   ```text
   BREVO_API_KEY=...             # the key from step 3
   BREVO_SENDER_EMAIL=...        # exactly the verified sender from step 2
   BREVO_SENDER_NAME=Quran Moallim
   ```

Without them, `POST /api/auth/request-reset/` returns `email_unavailable` (503)
for every caller and no code is created. With them, the response is always
`{ "ok": true }` and never reveals whether the email has an account.

Codes expire in 15 minutes (`RESET_CODE_MINUTES`), are stored only as a hash,
allow 5 verification attempts, and are rate-limited per account and per IP.

### Automatic class start and end

The backend exposes `/api/cron/lesson-lifecycle/` for a one-minute scheduler. Add
a long random `CRON_SECRET` to the Vercel project's Production environment
variables and redeploy; the scheduler must send it as
`Authorization: Bearer <CRON_SECRET>`.

**Hobby plans cannot run a per-minute Vercel cron.** An expression such as
`* * * * *` fails the deployment with:

```text
Hobby accounts are limited to daily cron jobs.
This cron expression would run more than once per day.
```

That is why `vercel.json` only schedules a **daily** safety-net run
(`0 0 * * *`). For real per-minute precision on Hobby, call the endpoint from an
external scheduler and send the `Authorization` header yourself:

- **Cloudflare Worker Cron Trigger** — free on Workers, minimum every minute.
  The `frontend` Worker already includes this: `worker.js` + `triggers.crons`
  in `frontend/wrangler.jsonc`. Set its `BACKEND_CRON_URL` variable to
  `https://<this-backend>/api/cron/lesson-lifecycle/` and store the same
  `CRON_SECRET` with `npx wrangler secret put CRON_SECRET`.
- **cron-job.org / Upstash QStash** — free tiers support one-minute intervals.
- **GitHub Actions** — free, but `schedule` is best-effort with a 5-minute
  minimum, so classes can end a few minutes late.

On Vercel Pro/Enterprise you can raise the cron back to `* * * * *`.

Scheduled lessons become live at their start time and end at
`start + duration`, whether or not a teacher or student has joined. Lifecycle is
also advanced opportunistically whenever lessons are listed or a classroom room
is joined, so the site still behaves correctly between scheduler runs. Connected
classroom sockets are closed at the scheduled end. Teachers can submit the class
report and homework after the class has ended.

### 2.5 WebSocket notes on Vercel

- WebSockets run on the same Function as the API; Fluid compute is enabled in
  `vercel.json`.
- A connection can stay open up to the function `maxDuration` (300s here). Add
  reconnect logic in the frontend and re-fetch room state on reconnect.
- Classroom and notification sockets require the API token as a WebSocket
  **subprotocol** (`nq-<40 hex chars>`), never in the URL. A room ID alone is
  not enough: the server checks the token user against the lesson's
  teacher/student/parent/admin list and the lesson's open time window.
- `REDIS_URL` makes messages cross Function instances **and** makes DRF
  throttles shared across instances (Django's cache uses the same Redis).
  Roster presence is kept per instance, so treat it as best-effort.
- On Pro/Enterprise you can raise `maxDuration` in `vercel.json` (up to 800s,
  or 1800s in the beta).

### 2.6 Local testing with Vercel env vars

This project reads real environment variables (no automatic `.env` loading).
After `vercel env pull`, export `.env.local` values in your shell, or use a
small loader such as `python-dotenv`. Never commit `.env.local`.

`vercel dev` also works (CLI ≥ 50.38.0) if you want to emulate the deployment.

---

## Startup setup wizard

The admin dashboard includes a one-time startup wizard. It opens for an admin
when setup has not yet been completed and can be reopened from **Admin →
Settings → Site Settings → Startup Setup Wizard**.

- Progress and the current step are autosaved to the database, so an admin can
  close the browser or resume after a device restart.
- The cleanup step is optional and category-based. It previews record counts
  and requires typing `DELETE TEST DATA` before deletion. Admin accounts,
  site settings, legal pages, and wizard progress are protected.
- CSV teacher/student imports accept a header row. Teachers need an email;
  students can be imported with a name and optional email/phone/course/parent.
  Imported users receive the temporary password entered for that import.
- Courses and packages can be entered one per line using the formats shown in
  the wizard. Privacy, Terms, and Refund page text can be saved there too.
- Legal document attachments are stored as URLs. Upload PDFs to your approved
  storage provider and paste the resulting link into the wizard.
- Take a database backup before using cleanup. The wizard does not create a
  hosted database backup automatically.

The wizard API is admin-only at `/api/startup-setup/`. Its database changes
are included in migrations `0003_startupsetup` and
`0004_startup_site_contact_fields`; deployments run migrations through the
existing build step.

## First setup (same as the old system)

1. Create the admin with `python manage.py createsuperuser` (local) or from the
   Django admin/Django shell on the host. Anonymous self-service admin signup
   has been removed.
2. In `/admin/`, fill in Site settings, Courses, Packages, FAQs, Slots, News,
   Legal pages.
3. Approve teacher applications from **Admin → Requests**. Approve with an
   explicit temporary password (the response shows it once so you can share it
   securely); only then is a teacher login created.
   Assign courses to the teacher in Django admin (or from the website's Admin →
   Teachers → Assign courses). Either path publishes the teacher on the Home
   page; clearing all courses hides them again.
4. Register students/parents. Admissions and progress are visible only to the
   account owner, their teacher and admins — a phone number or student ID alone
   does not unlock records.
5. After a student registration, the normal flow is **Availability → interest
   → private assignment** (all in the portal's **Classes** tab):
   1. The family opens **Availability** and sends **2–3 preferred time slots**
      (plus an optional teacher preference and note). Package choice sets the
      class length — e.g. 30 min for a 30-minute plan — and is snapshotted into
      the request. Admins and published teachers matching the course are
      notified; families are not shown candidate teacher names.
   2. Teachers open **Availability** and mark the slots they can teach. The
      family is notified only that “teachers are available” — no name is
      exposed until the final assignment.
   3. The family confirms one of the offered slots. Admins see the interested
      teachers privately and may assign **any published teacher**, not just an
      interested one. The family sees only the final teacher's name.
   4. Admin/system assignment creates a normal scheduled `Lesson` in both the
      student and teacher panels, with the selected time and package duration,
      notifies both sides, and the Join button appears 30 minutes before the
      start. A class is never left “scheduled” without a real teacher.
   Direct scheduling still works for staff: **Admin → Students → Schedule
   class** uses the assigned teacher first, then auto-reserves the least-busy
   published teacher for the course; if nobody is free it stays `requested`
   until assigned from **Classes → Confirm**. When no `durMin` override is
   given, direct bookings also inherit the student's package length.

---

## Tests

```bash
python manage.py test academy -v 2
```

The suite covers teacher-application approval, lesson edit/delete ownership and
open-class locking, admission/progress privacy, manual cash payments, and
WebSocket authentication/membership. It uses SQLite in memory; no services are
needed. Run it before pushing to GitHub.

---

## Database backup (hosted Postgres)

Backups are your responsibility on a managed database. Keep at least daily
backups for 30 days on the provider, and take a manual dump before upgrades:

```bash
# Dump (use the DATABASE_URL from Vercel)
pg_dump "$DATABASE_URL" -Fc -f noorquran-$(date +%Y%m%d).dump

# Restore into a *new* empty database
pg_restore --clean --if-exists -d "$DATABASE_URL" noorquran-YYYYMMDD.dump
```

Verify a restore quarterly by pointing a staging deployment at the restored
database and running `python manage.py check`. Never store dumps where the
frontend or a public bucket can read them; they contain student data.

---

## API endpoints

Base URL: `/api/`. Login returns a token — send it as
`Authorization: Token <token>` on later requests.

| Old RPC            | New endpoint                                  |
|--------------------|-----------------------------------------------|
| applyTeacher (application only, no login until approved) | POST /api/auth/teacher-apply/ |
| familySignup (self → `{students:[{id,course}]}`) | POST /api/auth/family-signup/ |
| addChild → `{student:{id,name,course}}` | POST /api/auth/add-child/ |
| login (email OR Student ID + password) | POST /api/auth/login/ |
| logout / me        | POST /api/auth/logout/, GET /api/auth/me/     |
| changePassword / updateProfile | POST /api/auth/change-password/, /api/auth/update-profile/ |
| requestReset / confirmReset | POST `/api/auth/request-reset/` `{email}` → `{ok:true}` (code emailed via Brevo), POST `/api/auth/confirm-reset/` `{email,code,newPassword}` → `{token,user}` |
| setupNeeded        | GET /api/auth/setup-needed/                   |
| getContent (settings nested + all lists + kpis) | GET /api/content/ |
| saveSettings (nested `{contact,fees,trial,hero,site,kpis}`) | PUT /api/settings/ (admin) |
| listCourses/saveCourse/deleteCourse | GET /api/courses/, POST, PATCH/DELETE /api/courses/:slug/ (create: `id` accepted as slug) |
| packages (full list incl. hidden; `durationMin` sets class length) | /api/packages/ (same pattern) |
| listReviews (full list)/saveReview/deleteReview | /api/reviews/ (same pattern, `r-` ids) |
| **submitReview** (parents/students only) | POST /api/reviews/submit/ (throttled 5/hour, saved hidden) |
| faqs/slots/steps/news (full lists)/pages | /api/faqs/, /api/slots/, /api/steps/, /api/news/ (`f-`/`s-`/`h-`/`n-` ids), PUT /api/pages/:slug/ |
| myRegs/listRegs (`{regs,total}`) | GET /api/admissions/mine/ (`?phone=` logged-out), GET /api/admissions/?limit= |
| saveReg/deleteReg/updateProgress/getProgress | POST /api/admissions/save/ (`{ok,id}`), DELETE /api/admissions/remove/?code=, POST /api/admissions/update_progress/, GET /api/admissions/progress_value/?studentId= |
| bookTrial/listBookings/decideBooking | POST /api/bookings/ (public lead → `{ok,id}`), GET /api/bookings/ (`{ok,total,bookings}`), POST /api/bookings/:ref/decide/ (admin supplies a matching `studentId`; the admin UI can create a login-ready admission first, reusing an existing parent login or creating a parent/student login with a temporary password) |
| fileRequest/listRequests/decideRequest | POST /api/requests/, GET /api/requests/, POST /api/requests/:id/decide/ |
| availability: create/list/interest/confirm_slot/assign/cancel | /api/class_requests/ (`CR-` ids); POST `/:id/interest/`, `/:id/confirm_slot/`, `/:id/assign/`, `/:id/cancel/` — candidate teachers stay admin-only |
| scheduleLesson/requestLesson/confirmLesson/cancelLesson/listLessons | /api/lessons/... (`L-` ids), GET /api/lessons/?from=&to=, POST /api/lessons/mark_attendance/, GET /api/lessons/live_rooms/ |
| saveQuiz/listQuizzes/submitQuiz/myAttempts | /api/quizzes/, POST /api/quizzes/:id/submit/, GET /api/attempts/?studentId= |
| saveAssignment/listAssignments/submitAssignment/gradeAssignment | /api/assignments/ + POST .../:id/submit\|grade/ |
| issueCertificate/verifyCertificate | POST /api/certs/issue/, GET /api/certs/verify/?code=NQ-... |
| saveInvoice/listInvoices/deleteInvoice | /api/invoices/... (family discount auto-applies) |
| requestCash (parent/student) | POST /api/invoices/:ref/request-cash/ → status `pending_cash` |
| payInvoice (staff confirms manual payment) | POST /api/invoices/:ref/pay/ `{method: cash\|bank\|other}` |
| sendMessage/listContacts/listThreads/listMessages/markMsgRead | /api/messages/... |
| saveMaterial/listMaterials/deleteMaterial | /api/materials/ (`MT-` ids) |
| fileComplaint/listComplaints/respondComplaint | /api/complaints/ (`CP-` ids) |
| savePayroll/listPayrolls/payPayroll/deletePayroll | /api/payrolls/ (`PR-` ids) |
| listNotifications/markNotifRead | GET /api/notifications/, POST /api/notifications/mark_read/ |
| admin users | GET /api/users/, POST /api/users/:id/... , /api/users/export/, /api/users/import_users/ |
| teacher profile + courses | GET+PUT /api/teachers/mine/, POST /api/teachers/:id/set_courses/ (`u-`/`t-` ids also work on the legacy `/api/users/:id/set_courses/`) |
| Live classroom WS | `ws(s)://HOST/ws/class/<room>/` — token in subprotocol `nq-<40 hex>`, JSON `{t: signal\|chat\|sync\|join\|leave, ...}` |
| Live notifications WS | `ws(s)://HOST/ws/notifs/` — token in subprotocol `nq-<40 hex>` |

---

## Remaining production notes

- Password-reset codes are emailed through Brevo. Set `BREVO_API_KEY` and
  `BREVO_SENDER_EMAIL` in Vercel; until then the endpoint returns 503 and no
  code is issued. Codes are never printed or returned by the API.
- Manual payment is cash/bank confirmed by staff. If a gateway is added later,
  keep `/pay/` staff/webhook-only and do not accept client-declared success.
- Back up the hosted Postgres database regularly (see Backup above).
- Accepted risks: tokens live in browser `localStorage` (XSS could read them);
  roster presence is per Function instance; the UI polls notifications over
  HTTP instead of keeping a live notification socket; Vercel caps sockets at
  `maxDuration` (300s) so the frontend reconnects.
