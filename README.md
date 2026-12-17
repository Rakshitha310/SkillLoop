# SkillLoop

SkillLoop is a skill-swap board for the general public. People post **offers** ("I can teach X") and **requests** ("I want to learn Y"), browse and filter other people's posts, and send **session requests** that the post owner accepts or declines.

**Swap matching** is SkillLoop's original feature. The dashboard lists people whose open offers fit what you want to learn, and marks a **two-way match** (shown first) when they also want to learn something you offer, so both sides gain from the swap.

## Features

- Register with name, e-mail, password and city; log in and log out (scrypt-hashed passwords, Flask-Login, signed cookie sessions)
- Public member profiles with city, short bio and skills; edit your profile, or delete your account with all its data
- Create, edit, close, reopen and delete your own listings (offers and requests); only the owner can change them
- Browse open listings (12 per page) with keyword search and category, type, format and city filters
- Listing pages show the owner's public profile and their other listings; members can report a listing once, with a reason
- Session requests with a message and a proposed time: send, accept, decline or cancel (pending / accepted / declined / cancelled)
- Contact details stay private: both e-mail addresses are shown only on accepted requests, and only to the two people involved
- Navigation badge with the number of pending requests waiting for you
- Dashboard: your listings, incoming and outgoing requests, and swap matches
- Simulated payments: offers can carry an optional price per session, and once a paid session is accepted the learner pays by card or PayPal (no real money moves)
- Seed script with 15 members, 40 listings in 8 categories, and session requests in every status

Out of scope: chat, ratings, email, uploads, real payment processing.

## Tech stack

Python 3.12, Flask (app factory and blueprints), Jinja2 templates with one responsive CSS file, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-WTF (forms and CSRF), Flask-Login, PostgreSQL (Neon in production, Docker locally), pytest with pytest-cov, ruff, GitHub Actions, Docker, and Vercel.

## Architecture

The code has three layers. Routes handle HTTP, services hold the business rules, and models define the data.

```
Browser ──> routes (blueprints) ──> services ──> models (SQLAlchemy) ──> PostgreSQL
            auth, main,             auth, posts,   User, Post,
            posts, sessions,        sessions,      SessionRequest,
            payments                matching,      Payment, Report
                                    payments
```

```
app/
  __init__.py      app factory: config, extensions, blueprints, error pages
  extensions.py    db, migrate, login_manager, csrf
  models.py        User, Post, SessionRequest, Payment, Report and the allowed values (categories, levels...)
  forms.py         WTForms with validation
  routes/          auth.py, main.py (home, dashboard), posts.py, sessions.py
  services/        auth.py, posts.py (search, ownership), sessions.py (request flow), matching.py
  templates/       Jinja2 pages, plus _macros.html for shared form fields and cards
config.py          reads SECRET_KEY and DATABASE_URL from the environment
migrations/        Alembic migrations
seed.py            demo data
wsgi.py            WSGI entry point (gunicorn, flask CLI, Vercel)
public/static/     style.css, served by Vercel's CDN in production and by Flask locally
tests/             pytest suite
```

**Data model:** a `User` has many `Post`s. A `SessionRequest` links a requester (`User`) to a `Post`, with a message and a status.

**Swap matching** (`app/services/matching.py`): a post matches another post when both are in the same category and their titles share at least one keyword. Keywords are compared case-insensitively, and short or filler words such as "learn" or "beginners" are ignored. User B is a swap match for user A when B offers something that matches one of A's requests, and B requests something that matches one of A's offers.

**Simulated payments** (`app/services/payments.py`): an offer may set a price per session; request posts and a price of 0 stay free swaps. When the owner accepts a paid session, the learner sees a **Pay** button on their dashboard. The checkout page offers a card or PayPal. Card details are checked (Luhn check on the number, MM/YY expiry not in the past, 3 or 4 digit CVC) and then discarded: only the brand and last four digits are stored, together with the amount and a `SIM-` reference. For PayPal only the account email is recorded. No payment provider is contacted. Use the test card `4242 4242 4242 4242` with any future expiry and CVC, or `4000 0000 0000 0002` to see a declined payment. Only the requester can pay, only once, and only after acceptance.

**Security:** passwords are hashed with Werkzeug, every form is CSRF-protected, only owners can edit, delete or answer requests (403 otherwise), the login redirect only follows local paths, and secrets come from environment variables only.

## Run locally

You need Python 3.12 and a PostgreSQL database. The easiest database is the one in Docker Compose (`docker compose up db`).

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env          # then set SECRET_KEY and DATABASE_URL
flask db upgrade              # create the tables
python seed.py                # load demo data
flask run                     # http://127.0.0.1:5000
```

Every demo user's password is `password123`. Demo e-mails are `<username>@example.org`. Log in as `james_k@example.org` to see Carlos Romero as a two-way swap match, or as `tom_baker@example.org` to see a revealed contact e-mail and pay for an accepted session. Run `python seed.py --reset` to wipe the data and seed again.

## Tests

By default the tests use an in-memory SQLite database, so they need no PostgreSQL. Set `TEST_DATABASE_URL` to run them against PostgreSQL, as CI does.

```bash
pytest --cov=app/services
ruff check .
```

They cover authentication, profiles and account deletion, listing CRUD, closing and permissions, browse filters and pagination, the request flow including cancelling and the contact-reveal rule, reports, swap matching, escaping of script input, and simulated payments.

GitHub Actions (`.github/workflows/ci.yml`) runs ruff and the tests against a PostgreSQL 16 service container on every push, and fails if service-layer coverage drops below 80 %.

## Docker

```bash
docker compose up --build
```

This starts PostgreSQL and the web app on http://localhost:8000, applies migrations and loads the seed data. The compose file uses a local-only `SECRET_KEY`; set `SECRET_KEY` in your shell to override it.

## Deploy to Vercel with Neon

1. Create a free project at [neon.tech](https://neon.tech) and copy its connection string (`postgresql://...?sslmode=require`). The pooled connection string is the better choice for serverless.
2. Create the tables and demo data in Neon from your machine. Put the Neon settings in `.env.production` (git ignores it):
   ```bash
   DATABASE_URL=<neon connection string>
   SECRET_KEY=<long random value>
   ```
   then run:
   ```bash
   dotenv -f .env.production run -- flask db upgrade
   dotenv -f .env.production run -- python seed.py
   ```
3. Import the repository in Vercel. Vercel detects Flask through the top-level `app` in `wsgi.py`; `vercel.json` only keeps tests and migrations out of the bundle, `.python-version` pins Python 3.12, and the stylesheet lives in `public/static/` so Vercel serves it from its CDN (Flask serves the same folder locally).
4. In the Vercel project settings, add the environment variables `DATABASE_URL` (the Neon connection string) and `SECRET_KEY` (a long random value, for example from `python -c "import secrets; print(secrets.token_hex(32))"`).
5. Deploy. Run step 2 again whenever a new migration is added.

`config.py` rewrites `postgres://` and `postgresql://` URLs to use the psycopg 3 driver, so you can paste the Neon string as it is.
