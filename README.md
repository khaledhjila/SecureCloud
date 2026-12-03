# SecureCloud — Secure File Management (Flask)

A Flask web application for secure file storage and management, with user authentication and per-user file isolation.

🔗 Live demo: https://securecloud-bhi6.onrender.com/

## Features

🔐 Authentication — user accounts with password hashing (Werkzeug) and Flask-Login sessions.

🛡️ Security — CSRF protection on every form, a file-type allow-list, a 10 MB upload cap, secure filenames, and per-user access control.

📁 File management — upload, list, download and delete your own files.

🗄️ Storage — SQLAlchemy models on PostgreSQL in production (SQLite in local dev); the secret key and database URL are read from environment variables, never hard-coded.

## Tech stack

Python · Flask · SQLAlchemy · Flask-Login · Flask-WTF (CSRF) · PostgreSQL / SQLite · Render

## Run locally

Install with `pip install -r requirements.txt`, set the `SECRET_KEY` environment variable, then run `python app.py`.

## Author

Khaled Hjila — Cloud, DevOps & Infrastructure Engineering Student · linkedin.com/in/khaled-hjila
