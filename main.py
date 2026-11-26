import os
from pathlib import Path
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Form, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pwdlib import PasswordHash
from sqlalchemy import or_
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware
from database import Base, engine, get_db
from models import User
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env",override=True)
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is missing. Please check your .env file.")

app = FastAPI(title="Student Portal")
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=False,  # Set True after deploying behind HTTPS.
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

Base.metadata.create_all(bind=engine)
password_hasher = PasswordHash.recommended()

def hash_password(password: str) -> str:
    """Return an Argon2id password hash; never store the original password."""
    return password_hasher.hash(password)

def verify_password(password: str, stored_hash: str) -> bool:
    try:
        return password_hasher.verify(password, stored_hash)
    except Exception:
        return False

def current_user(request: Request, db: Session):
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    return db.query(User).filter(User.id == user_id).first()

def page(request: Request, template: str, context: dict | None = None, status_code: int = 200):
    return templates.TemplateResponse(
        request=request,
        name=template,
        context=context or {},
        status_code=status_code,
    )

@app.get("/")
def home(request: Request):
    return page(request, "home.html")

@app.get("/register")
def register_page(request: Request):
    return page(request, "register.html", {"error": None})

@app.post("/register")
def register(
    request: Request,
    full_name: str = Form(...),
    username: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    account_type: str = Form(...),
    setup_key: str = Form(""),
    db: Session = Depends(get_db),
):
    full_name = full_name.strip()
    username = username.strip()
    email = email.strip().lower()

    if account_type not in ("student", "admin"):
        return page(request, "register.html",
                    {"error": "Invalid account type."}, 400)

    if not full_name or not username or not email:
        return page(request, "register.html",
                    {"error": "Please complete all fields."}, 400)

    if len(password) < 8:
        return page(request, "register.html",
                    {"error": "Password must contain at least 8 characters."}, 400)

    if password != confirm_password:
        return page(request, "register.html",
                    {"error": "Passwords do not match."}, 400)

    # Check Admin Setup Key
    if account_type == "admin":
        admin_key = os.getenv("ADMIN_SETUP_KEY")

    print("Admin key loaded:", bool(admin_key))
    print("Setup key received:", bool(setup_key))
    print("Keys match:", setup_key.strip() == admin_key.strip() if admin_key else False)
    if not admin_key or setup_key.strip() != admin_key.strip():
        return page(request, "register.html",
                        {"error": "Invalid Admin Setup Key."}, 403)

    # Check duplicate username or email
    existing = db.query(User).filter(
        or_(
            User.username == username,
            User.email == email
        )
    ).first()

    if existing:
        return page(request, "register.html",
                    {"error": "Username or email already exists."}, 400)

    # Save selected account type
    new_user = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hash_password(password),
        role=account_type
    )

    db.add(new_user)
    db.commit()

    return RedirectResponse(
        url=f"/login?role={account_type}&registered=1",
        status_code=303
    )

@app.get("/login")
def login_page(request: Request, role: str = "student", registered: int = 0):
    if role not in ("student", "admin"):
        role = "student"
    return page(request, "login.html", {
        "role": role,
        "error": None,
        "registered": registered,
    })
@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db),
):
    if role not in ("student", "admin"):
        role = "student"

    user = db.query(User).filter(User.username == username.strip()).first()

    if not user or user.role != role or not verify_password(password, user.password_hash):
        return page(request, "login.html", {
            "role": role,
            "error": "Invalid username or password for this account type.",
            "registered": 0,
        }, 401)

    request.session.clear()
    request.session["user_id"] = user.id
    return RedirectResponse(url="/dashboard", status_code=303)

@app.get("/dashboard")
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return page(request, "dashboard.html", {"user": user})

@app.get("/profile")
def profile(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return RedirectResponse(url="/", status_code=303)
    return page(request, "profile.html", {"user": user})

@app.get("/admin")
def admin_panel(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return RedirectResponse(url="/login?role=admin", status_code=303)
    if user.role != "admin":
        return page(request, "forbidden.html", {"user": user}, 403)
    student_count = db.query(User).filter(User.role == "student").count()
    return page(request, "admin.html", {"user": user, "student_count": student_count})

@app.get("/admin/students")
def student_list(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return RedirectResponse(url="/login?role=admin", status_code=303)
    if user.role != "admin":
        return page(request, "forbidden.html", {"user": user}, 403)

    students = db.query(User).filter(User.role == "student").order_by(User.id.desc()).all()
    return page(request, "students.html", {"user": user, "students": students})
@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)
