# Twevo

**Your Thoughts. Your Voice. Your Space.**

Twevo is a modern, minimal microblogging and social media platform built with Django.

## Screenshots

- Feed: add `screenshots/twevo_feed.png`
- Profile: add `screenshots/twevo_profile.png`
- Post detail: add `screenshots/twevo_post_detail.png`

## Features

- User registration, login, logout, and public profiles
- Avatar and bio profile editing
- Post creation, editing, deletion, images, search, and pagination
- Likes, comments, and follow/unfollow
- "For you" and "Following" feeds
- Clickable hashtags
- Responsive Bootstrap 5 interface with light/dark mode

## Tech stack

- Python 3.12
- Django 5.2
- SQLite in development and PostgreSQL-ready configuration
- Bootstrap 5 and Bootstrap Icons
- Pillow
- python-decouple
- pytest-django

## Project structure

```text
Twevo/
├── manage.py
├── requirements.txt
├── README.md
├── .gitignore
├── .env.example
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── apps/
│   ├── accounts/
│   └── tweets/
├── templates/
├── static/
└── media/
```

## Setup

1. Clone the repository and enter the project root.
2. Create a virtual environment with Python 3.12:
   ```powershell
   py -3.12 -m venv .venv
   ```
3. Install dependencies:
   ```powershell
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env`, then set `SECRET_KEY`, `DEBUG`, and `ALLOWED_HOSTS`.
5. Apply migrations:
   ```powershell
   .venv\Scripts\python.exe manage.py migrate
   ```
6. Create an administrator account:
   ```powershell
   .venv\Scripts\python.exe manage.py createsuperuser
   ```
7. Seed optional demo content:
   ```powershell
   .venv\Scripts\python.exe manage.py seed_demo
   ```
8. Start the development server:
   ```powershell
   .venv\Scripts\python.exe manage.py runserver
   ```

The app is available at `http://127.0.0.1:8000/`.

## Brand colours

Twevo uses an indigo and electric-blue identity with teal and orange accents:

- Primary: `#635BFF`
- Primary hover: `#5145E5`
- Secondary: `#14B8A6`
- Accent: `#F97316`
- Light background: `#F8FAFC`
- Dark background: `#0B1020`

## PostgreSQL

Set `DATABASE_URL` to a PostgreSQL URL in `.env`, for example:

```text
DATABASE_URL=postgres://user:password@localhost:5432/tweet_app
```

Install the project PostgreSQL driver before deploying: `pip install psycopg[binary]`.

## Tests

Run the Django test suite:

```powershell
.venv\Scripts\python.exe manage.py test
```

Run a single app suite:

```powershell
.venv\Scripts\python.exe manage.py test apps.accounts apps.tweets
```
