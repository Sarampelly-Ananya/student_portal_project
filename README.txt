STUDENT PORTAL - SETUP (Windows PowerShell)

1. Extract this ZIP file.
2. Open the extracted student_portal_project folder in VS Code.
3. Open Terminal > New Terminal. Make sure the terminal is inside this folder.
4. Create and activate a virtual environment (if you do not already have one):

   python -m venv venv
   .\venv\Scripts\Activate.ps1

   If PowerShell blocks activation, run:
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\venv\Scripts\Activate.ps1

5. Install packages:

   python -m pip install -r requirements.txt

6. Create your .env file:
   - Make a copy of .env.example
   - Rename the copy to .env
   - Change SECRET_KEY to a long random private value.
   - Do not share or upload your .env file.

7. Start the website:

   python -m uvicorn main:app --reload

8. Open these pages in your browser:

   Home:      http://127.0.0.1:8000/
   Login:     http://127.0.0.1:8000/login
   Register:  http://127.0.0.1:8000/register
   Dashboard: http://127.0.0.1:8000/dashboard

   Dashboard requires a registered and logged-in account.

FEATURES
- Home, Login, Register, Dashboard pages.
- SQLite database created automatically as student_portal.db.
- SQLAlchemy ORM.
- Argon2 password hashing via pwdlib.
- Session-based login and logout.
- Admin-only students page with a backend role check.
- No images, JavaScript, or favicon required.

MAKE AN EXISTING USER AN ADMIN (optional)
Register a normal account first. Stop the server with Ctrl+C.
Open the SQLite database using a SQLite database viewer or Python, and update
that account's role to 'admin'. Example using Python from this folder:

   python -c "import sqlite3; c=sqlite3.connect('student_portal.db'); c.execute(\"UPDATE users SET role='admin' WHERE username=?\", ('YOUR_USERNAME',)); c.commit(); c.close()"

Replace YOUR_USERNAME with the username you registered. Restart the server
and log in again. Only do this for an account you control.

IMPORTANT
- This project is configured for local development (http://127.0.0.1:8000).
- For deployment, use HTTPS, set secure cookie settings, add CSRF protection,
  and use a strong secret key.
- If you already have an older student_portal.db with a different table
  structure, back it up before changing it. create_all() does not migrate
  existing database columns.
