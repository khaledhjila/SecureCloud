import os
import uuid
from pathlib import Path

from flask import (
    Flask,
    render_template_string,
    request,
    redirect,
    url_for,
    flash,
    send_from_directory,
    abort,
)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_wtf.csrf import CSRFProtect
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "uploads"
UPLOAD_FOLDER.mkdir(exist_ok=True)

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY")
if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY environment variable is required")

database_url = os.environ.get("DATABASE_URL")

if database_url and database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif database_url and database_url.startswith("postgresql://"):
    database_url = database_url.replace("postgresql://", "postgresql+psycopg2://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = (
    database_url or "sqlite:///" + str(BASE_DIR / "securecloud.db")
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {
    "pdf", "png", "jpg", "jpeg", "txt", "csv",
    "docx", "xlsx", "pptx", "zip"
}

db = SQLAlchemy(app)

# Protect POST forms against CSRF attacks.
csrf = CSRFProtect(app)

login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)


# --------------------------------------------------
# 2. DATABASE MODELS
# --------------------------------------------------

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)

    files = db.relationship(
        "FileRecord",
        backref="owner",
        lazy=True,
        cascade="all, delete-orphan",
    )


class FileRecord(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(100), unique=True, nullable=False)
    size = db.Column(db.Integer, nullable=False)
    uploaded_at = db.Column(
        db.DateTime,
        server_default=db.func.current_timestamp(),
        nullable=False,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False,
        index=True,
    )


@login_manager.user_loader
def load_user(user_id):
    try:
        return db.session.get(User, int(user_id))
    except (ValueError, TypeError):
        return None


# --------------------------------------------------
# 3. HTML TEMPLATE
# --------------------------------------------------

PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>SecureCloud</title>
    <style>
        * { box-sizing: border-box; }

        body {
            margin: 0;
            font-family: Arial, sans-serif;
            background: #0f172a;
            color: #f8fafc;
        }

        header {
            padding: 22px 8%;
            border-bottom: 1px solid #334155;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 15px;
            flex-wrap: wrap;
        }

        .logo { font-size: 25px; font-weight: bold; }
        .logo span { color: #38bdf8; }

        header a, .text-link {
            color: #7dd3fc;
            text-decoration: none;
        }

        main {
            max-width: 1000px;
            margin: 45px auto;
            padding: 24px;
        }

        .panel {
            background: #1e293b;
            border: 1px solid #334155;
            padding: 28px;
            border-radius: 15px;
            margin-bottom: 22px;
        }

        h1 { color: #7dd3fc; }
        p { color: #cbd5e1; line-height: 1.6; }

        input[type="text"],
        input[type="password"],
        input[type="file"] {
            display: block;
            width: 100%;
            margin: 12px 0;
            padding: 12px;
            border-radius: 8px;
            border: 1px solid #475569;
            background: #0f172a;
            color: white;
        }

        button, .button {
            display: inline-block;
            padding: 11px 16px;
            border: 0;
            border-radius: 8px;
            background: #0284c7;
            color: white;
            text-decoration: none;
            cursor: pointer;
            font-size: 15px;
        }

        button:hover, .button:hover { background: #0369a1; }
        .danger { background: #b91c1c; }
        .danger:hover { background: #991b1b; }

        .links {
            display: flex;
            gap: 12px;
            flex-wrap: wrap;
            margin-top: 18px;
        }

        .message {
            background: #334155;
            border-radius: 8px;
            padding: 13px;
            margin-bottom: 15px;
        }

        .file-list { list-style: none; padding: 0; }

        .file-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 14px;
            flex-wrap: wrap;
            border-bottom: 1px solid #334155;
            padding: 16px 0;
        }

        .file-name {
            overflow-wrap: anywhere;
            font-weight: bold;
        }

        .file-info { color: #94a3b8; font-size: 13px; margin-top: 6px; }
        .empty { color: #94a3b8; }
        footer { text-align: center; color: #94a3b8; padding: 28px; }

        @media (max-width: 600px) {
            main { margin: 20px auto; padding: 14px; }
            .panel { padding: 20px; }
            header { padding: 18px 5%; }
        }
    </style>
</head>
<body>
<header>
    <div class="logo">Secure<span>Cloud</span></div>
    <div>
        {% if current_user.is_authenticated %}
            Signed in as {{ current_user.username }}
            &nbsp;|&nbsp;
            <a href="{{ url_for('dashboard') }}">Dashboard</a>
        {% else %}
            Secure File Platform
        {% endif %}
    </div>
</header>

<main>
    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    {% if page == "home" %}
        <section class="panel">
            <h1>Welcome to SecureCloud</h1>
            <p>
                A local cloud file management prototype built with
                Python, Flask and SQLite.
            </p>
            <p>Create an account to upload and manage your own files.</p>
            <div class="links">
                <a class="button" href="{{ url_for('register') }}">Create account</a>
                <a class="button" href="{{ url_for('login') }}">Log in</a>
            </div>
        </section>

    {% elif page == "register" %}
        <section class="panel">
            <h1>Create account</h1>
            <p>Username: 3–80 characters. Password: at least 8 characters.</p>
            <form method="post">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                <input name="username" type="text"
                       minlength="3" maxlength="80"
                       placeholder="Username" autocomplete="username" required>
                <input name="password" type="password"
                       minlength="8" placeholder="Password"
                       autocomplete="new-password" required>
                <button type="submit">Create account</button>
            </form>
            <p><a class="text-link" href="{{ url_for('login') }}">Already registered? Log in</a></p>
        </section>

    {% elif page == "login" %}
        <section class="panel">
            <h1>Log in</h1>
            <form method="post">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                <input name="username" type="text"
                       maxlength="80" placeholder="Username"
                       autocomplete="username" required>
                <input name="password" type="password"
                       placeholder="Password" autocomplete="current-password" required>
                <button type="submit">Log in</button>
            </form>
            <p><a class="text-link" href="{{ url_for('register') }}">Create a new account</a></p>
        </section>

    {% elif page == "dashboard" %}
        <section class="panel">
            <h1>Private Dashboard</h1>
            <p>Welcome, <strong>{{ current_user.username }}</strong>!</p>
            <p>Your account is active. Uploads are limited to 10 MB per file.</p>
            <div class="links">
                <a class="button" href="{{ url_for('home') }}">Home</a>
                <form method="post" action="{{ url_for('logout') }}">
                    <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                    <button type="submit">Log out</button>
                </form>
            </div>
        </section>

        <section class="panel">
            <h2>Upload a file</h2>
            <p>Allowed extensions: PDF, PNG, JPG, TXT, CSV, DOCX, XLSX, PPTX and ZIP.</p>
            <form method="post" action="{{ url_for('upload_file') }}"
                  enctype="multipart/form-data">
                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                <input type="file" name="file" required>
                <button type="submit">Upload file</button>
            </form>
        </section>

        <section class="panel">
            <h2>My files ({{ files|length }})</h2>
            {% if files %}
                <ul class="file-list">
                {% for file in files %}
                    <li class="file-item">
                        <div>
                            <div class="file-name">{{ file.original_name }}</div>
                            <div class="file-info">
                                {{ "%.1f"|format(file.size / 1024) }} KB
                                &nbsp;·&nbsp; Uploaded {{ file.uploaded_at }}
                            </div>
                        </div>
                        <div class="links">
                            <a class="button"
                               href="{{ url_for('download_file', file_id=file.id) }}">Download</a>
                            <form method="post"
                                  action="{{ url_for('delete_file', file_id=file.id) }}"
                                  onsubmit="return confirm('Delete this file?');">
                                <input type="hidden" name="csrf_token" value="{{ csrf_token() }}">
                                <button class="danger" type="submit">Delete</button>
                            </form>
                        </div>
                    </li>
                {% endfor %}
                </ul>
            {% else %}
                <p class="empty">You have not uploaded any files yet.</p>
            {% endif %}
        </section>
    {% endif %}
</main>

<footer>SecureCloud · Open-source student project</footer>
</body>
</html>
"""


# --------------------------------------------------
# 4. HELPER FUNCTIONS
# --------------------------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def get_owned_file(file_id):
    # Always scope file lookups to the authenticated user.
    file_record = FileRecord.query.filter_by(
        id=file_id,
        user_id=current_user.id,
    ).first()

    if file_record is None:
        abort(404)

    return file_record


# --------------------------------------------------
# 5. HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    return render_template_string(PAGE, page="home")


# --------------------------------------------------
# 6. REGISTRATION
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not 3 <= len(username) <= 80:
            flash("Username must contain between 3 and 80 characters.")
        elif len(password) < 8:
            flash("Password must contain at least 8 characters.")
        elif User.query.filter_by(username=username).first():
            flash("That username is already registered.")
        else:
            user = User(
                username=username,
                password_hash=generate_password_hash(password),
            )
            db.session.add(user)
            db.session.commit()

            login_user(user)
            flash("Account created successfully.")
            return redirect(url_for("dashboard"))

    return render_template_string(PAGE, page="register")


# --------------------------------------------------
# 7. LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Login successful.")
            return redirect(url_for("dashboard"))

        flash("Invalid username or password.")

    return render_template_string(PAGE, page="login")


# --------------------------------------------------
# 8. DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():
    files = (
        FileRecord.query
        .filter_by(user_id=current_user.id)
        .order_by(FileRecord.uploaded_at.desc())
        .all()
    )

    return render_template_string(
        PAGE,
        page="dashboard",
        files=files,
    )


# --------------------------------------------------
# 9. UPLOAD FILE
# --------------------------------------------------

@app.route("/upload", methods=["POST"])
@login_required
def upload_file():
    uploaded = request.files.get("file")

    if uploaded is None or not uploaded.filename:
        flash("Please choose a file.")
        return redirect(url_for("dashboard"))

    original_name = secure_filename(uploaded.filename)

    if not original_name:
        flash("Invalid filename.")
        return redirect(url_for("dashboard"))

    if not allowed_file(original_name):
        flash("File type not allowed.")
        return redirect(url_for("dashboard"))

    # Generate an internal filename instead of trusting the user filename.
    stored_name = uuid.uuid4().hex
    extension = original_name.rsplit(".", 1)[1].lower()
    stored_name = f"{stored_name}.{extension}"

    destination = UPLOAD_FOLDER / stored_name

    try:
        uploaded.save(destination)
        size = destination.stat().st_size

        record = FileRecord(
            original_name=original_name,
            stored_name=stored_name,
            size=size,
            user_id=current_user.id,
        )

        db.session.add(record)
        db.session.commit()

    except Exception:
        db.session.rollback()

        if destination.exists():
            destination.unlink()

        app.logger.exception("File upload failed.")
        flash("Upload failed. Please try again.")
        return redirect(url_for("dashboard"))

    flash("File uploaded successfully.")
    return redirect(url_for("dashboard"))


# --------------------------------------------------
# 10. DOWNLOAD FILE
# --------------------------------------------------

@app.route("/download/<int:file_id>")
@login_required
def download_file(file_id):
    record = get_owned_file(file_id)
    path = UPLOAD_FOLDER / record.stored_name

    if not path.is_file():
        abort(404)

    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        record.stored_name,
        as_attachment=True,
        download_name=record.original_name,
    )


# --------------------------------------------------
# 11. DELETE FILE
# --------------------------------------------------

@app.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete_file(file_id):
    record = get_owned_file(file_id)
    path = UPLOAD_FOLDER / record.stored_name

    try:
        if path.is_file():
            path.unlink()

        db.session.delete(record)
        db.session.commit()

    except Exception:
        db.session.rollback()
        app.logger.exception("File deletion failed.")
        flash("Could not delete the file. Please try again.")
        return redirect(url_for("dashboard"))

    flash("File deleted successfully.")
    return redirect(url_for("dashboard"))


# --------------------------------------------------
# 12. LOGOUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have logged out.")
    return redirect(url_for("home"))


# --------------------------------------------------
# 13. ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(413)
def file_too_large(error):
    flash("File is too large. The maximum size is 10 MB.")
    return redirect(url_for("dashboard")), 303


# --------------------------------------------------
# 14. CREATE DATABASE TABLES AND RUN
# --------------------------------------------------

with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=False)
