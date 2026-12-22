SMART CLASSROOM MANAGEMENT SYSTEM
College: Bharathiar University
Department: B.Sc Computer Science
Class: III Year

REQUIREMENTS
- Windows 10/11
- Python 3.10 or newer
- Visual Studio Code

INSTALLATION
1. Extract this ZIP to a folder, for example C:\SmartClassroom.
2. Open that folder in VS Code.
3. Open Terminal > New Terminal.
4. Run:
   py -m venv .venv
   .venv\Scripts\activate
   py -m pip install -r requirements.txt
   py -m flask --app app init-db
   py -m flask --app app run --debug
5. Open http://127.0.0.1:5000 in Chrome.

DEMO LOGIN
Staff:
  staff@classroom.local
  Staff@123

Student:
  student@classroom.local
  Student@123

IMPORTANT
- Change demo passwords and SECRET_KEY before deploying or using real student data.
- This is a working starter implementation for local development, not a production-secure hosted system.
- Use HTTPS, stronger admin controls, backups, CSRF protection, audit logs, and proper privacy review before real deployment.
- Uploaded files are stored locally in the uploads folder.
- Initial database is created with the init-db command.
