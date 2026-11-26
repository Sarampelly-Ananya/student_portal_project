"""Run this script to create an administrator account securely."""
from getpass import getpass

from database import Base, engine, SessionLocal
from main import hash_password
from models import User

Base.metadata.create_all(bind=engine)

db = SessionLocal()
try:
    print("Create an administrator account")
    full_name = input("Full name: ").strip()
    username = input("Username: ").strip()
    email = input("Email: ").strip().lower()
    password = getpass("Password (minimum 8 characters): ")
    confirm = getpass("Confirm password: ")

    if not all([full_name, username, email]):
        raise SystemExit("All fields are required.")
    if len(password) < 8:
        raise SystemExit("Password must contain at least 8 characters.")
    if password != confirm:
        raise SystemExit("Passwords do not match.")

    existing = db.query(User).filter(
        (User.username == username) | (User.email == email)
    ).first()
    if existing:
        raise SystemExit("That username or email is already registered.")

    admin = User(
        full_name=full_name,
        username=username,
        email=email,
        password_hash=hash_password(password),
        role="admin",
    )
    db.add(admin)
    db.commit()
    print("Admin account created. Open http://127.0.0.1:8000/login?role=admin")
finally:
    db.close()
