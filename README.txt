STUDENT PORTAL - FASTAPI + SQLITE + ARGON2

1. Open this folder in VS Code.
2. Create and activate a virtual environment (PowerShell):
   py -m venv venv
   .\venv\Scripts\Activate.ps1

3. Install packages:
   python -m pip install -r requirements.txt

4. Create .env:
   Copy-Item .env.example .env
   Open .env and replace SECRET_KEY with a long random value.

5. Create the first admin account:
   python create_admin.py
   Enter the admin name, username, email and password when prompted.
   Password input is hidden while typing. It is hashed with Argon2id.

6. Start the app:
   python -m uvicorn main:app --reload

7. Open:
   http://127.0.0.1:8000/

FEATURES
- Student registration supports any number of student accounts.
- All public registrations are assigned role="student".
- Student and Admin have separate login choices.
- Student and Admin both use /dashboard and /profile.
- Only Admin can access /admin and /admin/students.
- Admin can view all registered students.
- Logout clears the login session.
- Passwords are hashed using Argon2id before they are stored.
- The original password is never stored in the database.

PASSWORD SECURITY
Example input: MyPassword@123
The application calls hash_password(password), using pwdlib's Argon2
hasher. SQLite stores a hash beginning with a value similar to:
$argon2id$v=19$...
The actual hash is different each time because a random salt is used.
Never put real passwords in source code or share them.

DATABASE
The SQLite file student_portal.db is created automatically in this folder.
The users table stores full_name, username, email, password_hash and role.

ACCESS RULES
/login: Student and Admin
/dashboard: Student and Admin (after login)
 /profile: Student and Admin (after login)
/admin: Admin only
/admin/students: Admin only

For local development, the session cookie uses HTTPS-only=False.
For a real HTTPS deployment, set https_only=True and use a strong secret.
