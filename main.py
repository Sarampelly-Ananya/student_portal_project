from pathlib import Path
import os

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pwdlib import PasswordHash
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from database import Base, engine, get_db
from models import User

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is missing. Copy .env.example to .env and set SECRET_KEY."
    )

app = FastAPI(title="Student Portal")

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=False,  # Set True when deployed behind HTTPS.
)

app.mount(
    "/static",
    StaticFiles(directory=str(BASE_DIR / "static")),
    name="static",
)

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))
password_hasher = PasswordHash.recommended()

# Create tables when the application starts.
Base.metadata.create_all(bind=engine)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hasher.verify(password, stored_hash)
    except Exception:
        # Also safely rejects old plaintext or invalid password values.
        return False


def get_current_user(request: Request, db: Session) -> User | None:
    user_id = request.session.get("user_id")
    if user_id is None:
        return None

    user = db.get(User, user_id)
    if user is None:
        request.session.clear()
    return user


def render_template(request: Request, template_name: str, context: dict | None = None, status_code: int = 200):
    page_context = context or {}
    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context=page_context,
        status_code=status_code,
    )


@app.get("/")
def home(request: Request):
    return render_template(request, "home.html")


@app.get("/register")
def register_page(request: Request):
    return render_template(request, "register.html")


@app.post("/register")
def register(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    full_name = full_name.strip()
    username = username.strip()
    email = email.strip().lower()

    if len(full_name) < 2 or len(username) < 3:
        return render_template(
            request, "register.html",
            {"error": "Enter a name and a username with at least 3 characters."},
            400,
        )

    if len(password) < 8:
        return render_template(
            request, "register.html",
            {"error": "Password must contain at least 8 characters."},
            400,
        )

    if password != confirm_password:
        return render_template(
            request, "register.html",
            {"error": "Passwords do not match."},
            400,
        )

    username_exists = db.scalar(select(User).where(User.username == username))
    if username_exists:
        return render_template(
            request, "register.html",
            {"error": "That username is already registered."},
            400,
        )

    email_exists = db.scalar(select(User).where(User.email == email))
    if email_exists:
        return render_template(
            request, "register.html",
            {"error": "That email address is already registered."},
            400,
        )

    user = User(
        full_name=full_name,
        username=username,
        email=email,
        password=hash_password(password),
        role="student",
    )
    db.add(user)
    db.commit()

    return RedirectResponse(url="/login?registered=1", status_code=303)


@app.get("/login")
def login_page(request: Request):
    return render_template(
        request,
        "login.html",
        {"registered": request.query_params.get("registered") == "1"},
    )


@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(User.username == username.strip()))

    if user is None or not verify_password(password, user.password):
        return render_template(
            request, "login.html",
            {"error": "Invalid username or password."},
            400,
        )

    request.session.clear()
    request.session["user_id"] = user.id
    return RedirectResponse(url="/dashboard", status_code=303)


@app.get("/dashboard")
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user is None:
        return RedirectResponse(url="/login", status_code=303)

    total_students = db.scalar(
        select(func.count(User.id)).where(User.role == "student")
    ) or 0

    return render_template(
        request,
        "dashboard.html",
        {"user": user, "total_students": total_students},
    )


@app.get("/admin/students")
def admin_students(request: Request, db: Session = Depends(get_db)):
    user = get_current_user(request, db)
    if user is None:
        return RedirectResponse(url="/login", status_code=303)

    # Backend role check: hiding an admin link in HTML is not security.
    if user.role != "admin":
        return render_template(
            request, "forbidden.html",
            {"message": "You do not have permission to view this page."},
            403,
        )

    students = db.scalars(
        select(User).where(User.role == "student").order_by(User.id)
    ).all()

    return render_template(
        request, "admin_students.html",
        {"user": user, "students": students},
    )


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)
