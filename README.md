# Twevo

**Your Thoughts. Your Voice. Your Space.**

Twevo is a Django social app for sharing short posts, discovering other people, and joining conversations. Create a profile, follow accounts, and browse a personalized or following-only feed.

## Screenshots

Add screenshots to `docs/screenshots/` to replace these placeholders:

![Twevo home feed](docs/screenshots/home-feed.png)

![Twevo profile](docs/screenshots/profile.png)

![Twevo post detail](docs/screenshots/post-detail.png)

## Features

- Register, sign in, and sign out; view public user profiles.
- Add a profile bio and upload an avatar (JPEG, PNG, or WebP, up to 2 MB).
- Create, edit, and delete your own posts. Posts support up to 280 characters and an optional JPEG, PNG, or WebP image (up to 5 MB).
- Browse the For you and Following feeds; feeds are paginated with 10 posts per page.
- Search posts by text, username, or hashtag; hashtags in posts link to matching search results.
- Like and unlike posts, comment on posts, and delete your own comments.
- Follow and unfollow other accounts.
- Copy a post link using its Share action.
- See popular hashtags from the posts currently displayed.
- Use the responsive interface with light and dark themes.

## Tech stack

- Python 3.12 and Django 5.2
- MySQL with `utf8mb4` when configured with `DATABASE_URL`; SQLite is the fallback when it is unset.
- Bootstrap 5, Bootstrap Icons, and Inter
- Pillow for image uploads
- `python-decouple` and `dj-database-url` for configuration
- Django's test runner and `pytest-django`

## Project structure

```text
Twevo/
├── manage.py
├── requirements.txt
├── .env.example
├── README.md
├── apps/
│   ├── accounts/
│   │   ├── migrations/
│   │   ├── models.py
│   │   ├── views.py
│   │   ├── urls.py
│   │   └── tests.py
│   └── tweets/
│       ├── migrations/
│       ├── management/commands/seed_demo.py
│       ├── templatetags/tweet_extras.py
│       ├── models.py
│       ├── views.py
│       ├── urls.py
│       └── tests.py
├── config/
│   ├── settings/
│   │   ├── base.py
│   │   ├── dev.py
│   │   └── prod.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
├── templates/
│   ├── accounts/
│   ├── partials/
│   └── tweets/
├── static/
│   ├── css/
│   ├── images/
│   └── js/
├── media/
└── docs/
    └── screenshots/
```

## Local setup

The commands below use PowerShell on Windows. Replace `<repository-url>` with the repository's clone URL.

1. Clone the repository and enter the project directory:

   ```powershell
   git clone <repository-url> twevo
   cd twevo
   ```

2. Create and activate a Python 3.12 virtual environment:

   ```powershell
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the project and database dependencies:

   ```powershell
   python -m pip install -r requirements.txt dj-database-url mysqlclient
   ```

4. Create a MySQL database and user. Run these statements in your MySQL client, replacing the example password with a secure one:

   ```sql
   CREATE DATABASE twevo CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'twevo_user'@'localhost' IDENTIFIED BY 'change-this-password';
   GRANT ALL PRIVILEGES ON twevo.* TO 'twevo_user'@'localhost';
   ```

5. Copy the example environment file and configure it:

   ```powershell
   Copy-Item .env.example .env
   ```

   In `.env`, set `DATABASE_URL` to your MySQL connection:

   ```text
   DATABASE_URL=mysql://twevo_user:change-this-password@127.0.0.1:3306/twevo?charset=utf8mb4
   ```

   Set `SECRET_KEY` to a private random value. To use the SQLite fallback instead, leave `DATABASE_URL` empty.

6. Apply database migrations:

   ```powershell
   python manage.py migrate
   ```

7. Create an administrator account:

   ```powershell
   python manage.py createsuperuser
   ```

8. Start the development server:

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/` in your browser.

## Run tests

Run the complete Django test suite:

```powershell
python manage.py test
```

Or run the account and post app tests:

```powershell
python manage.py test apps.accounts apps.tweets
```

## Testing multiple accounts

Each browser profile has its own login session. To test multiple accounts at once, sign in to a different account in a separate browser or an incognito/private window.

## Roadmap

- REST API - Complete

## REST API

The versioned REST API is available at `http://127.0.0.1:8000/api/v1/`.

Interactive API documentation is available at:

- Swagger UI: `http://127.0.0.1:8000/api/docs/`
- ReDoc: `http://127.0.0.1:8000/api/redoc/`
- OpenAPI schema: `http://127.0.0.1:8000/api/schema/`

### Get a token

Register and receive a token:

```powershell
curl -X POST http://127.0.0.1:8000/api/v1/auth/register/ `
  -H "Content-Type: application/json" `
  -d '{\"username\":\"alice\",\"email\":\"alice@example.com\",\"password\":\"StrongPass!123\"}'
```

Or log in:

```powershell
curl -X POST http://127.0.0.1:8000/api/v1/auth/login/ `
  -H "Content-Type: application/json" `
  -d '{\"username\":\"alice\",\"password\":\"StrongPass!123\"}'
```

Send the returned token in protected requests:

```powershell
curl http://127.0.0.1:8000/api/v1/auth/me/ `
  -H "Authorization: Token <key>"
```

In Swagger UI, click **Authorize**, enter `Token <key>`, and send requests.

### Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/auth/register/` | Register and receive a token |
| POST | `/api/v1/auth/login/` | Log in and receive a token |
| POST | `/api/v1/auth/logout/` | Delete the current token |
| GET | `/api/v1/auth/me/` | Get the current user |
| GET | `/api/v1/users/` | Search and list public profiles |
| GET | `/api/v1/users/<username>/` | Get a public profile |
| PATCH | `/api/v1/users/me/` | Update the current user's bio/avatar |
| POST | `/api/v1/users/<username>/follow/` | Toggle following |
| GET | `/api/v1/users/<username>/followers/` | List followers |
| GET | `/api/v1/users/<username>/following/` | List following |
| GET/POST | `/api/v1/tweets/` | List or create tweets |
| GET/PATCH/PUT/DELETE | `/api/v1/tweets/<id>/` | Retrieve or manage an owned tweet |
| GET/POST | `/api/v1/tweets/<id>/comments/` | List or create comments |
| DELETE | `/api/v1/comments/<id>/` | Delete an owned comment |
| POST | `/api/v1/tweets/<id>/like/` | Toggle a like |

Tweet filters include `author=<username>`, `search=<text>`, `hashtag=<tag>`, and `feed=following`. List endpoints are paginated with 10 items per page.

### Run API tests

```powershell
.\\.venv\Scripts\python.exe -m pytest -q
```
