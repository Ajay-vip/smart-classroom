import os
from datetime import datetime, date, time
from functools import wraps
from flask import Flask, render_template, redirect, url_for, request, flash, abort, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

ROOT = os.path.abspath(os.path.dirname(__file__))
UPLOADS = os.path.join(ROOT, "uploads")
os.makedirs(UPLOADS, exist_ok=True)
ALLOWED = {"pdf", "doc", "docx", "ppt", "pptx", "png", "jpg", "jpeg"}

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "replace-this-before-real-deployment")
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(ROOT, "classroom.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = UPLOADS
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    register_no = db.Column(db.String(40), unique=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")

    # Personal details
    date_of_birth = db.Column(db.String(20))
    gender = db.Column(db.String(20))
    aadhaar_last4 = db.Column(db.String(4))
    mobile = db.Column(db.String(15))
    guardian_name = db.Column(db.String(120))
    guardian_mobile = db.Column(db.String(15))
    address = db.Column(db.Text)
    blood_group = db.Column(db.String(10))
    photo_filename = db.Column(db.String(255))

    # Academic details
    college_name = db.Column(db.String(160))
    department = db.Column(db.String(120))
    year = db.Column(db.String(30))
    semester = db.Column(db.String(30))
    admission_no = db.Column(db.String(40))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    attendance_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)
    student = db.relationship("User", backref="attendance_records")
    __table_args__ = (db.UniqueConstraint("student_id", "attendance_date"),)

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text)
    deadline = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey("assignment.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    submitted_at = db.Column(db.DateTime, default=datetime.utcnow)
    marks = db.Column(db.Float)
    feedback = db.Column(db.Text)
    assignment = db.relationship("Assignment", backref="submissions")
    student = db.relationship("User", backref="submissions")
    __table_args__ = (db.UniqueConstraint("assignment_id", "student_id"),)

class Exam(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(120), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    venue = db.Column(db.String(120))

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Material(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def staff_only(fn):
    @wraps(fn)
    @login_required
    def wrapped(*args, **kwargs):
        if current_user.role != "staff":
            abort(403)
        return fn(*args, **kwargs)
    return wrapped

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED

@app.context_processor
def common_values():
    return {"today": date.today(), "current_time": datetime.now}

@app.route("/")
def index():
    return redirect(url_for("dashboard" if current_user.is_authenticated else "login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form.get("email", "").strip().lower()).first()
        if user and user.check_password(request.form.get("password", "")):
            login_user(user)
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "staff":
        return render_template("staff_dashboard.html",
            student_count=User.query.filter_by(role="student").count(),
            assignment_count=Assignment.query.count(),
            submission_count=Submission.query.count(),
            exam_count=Exam.query.count(),
            recent=Assignment.query.order_by(Assignment.created_at.desc()).limit(5).all())
    assignments = Assignment.query.order_by(Assignment.deadline.asc()).all()
    submitted = {s.assignment_id for s in Submission.query.filter_by(student_id=current_user.id).all()}
    exams = Exam.query.filter(Exam.exam_date >= date.today()).order_by(Exam.exam_date.asc()).limit(6).all()
    announcements = Announcement.query.order_by(Announcement.created_at.desc()).limit(5).all()
    return render_template("student_dashboard.html", assignments=assignments, submitted=submitted,
                           exams=exams, announcements=announcements)

@app.route("/staff/students", methods=["GET", "POST"])
@staff_only
def students():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        reg = request.form.get("register_no", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not all([name, reg, email, password]):
            flash("Please fill all fields.", "error")
        elif User.query.filter((User.email == email) | (User.register_no == reg)).first():
            flash("Email or register number already exists.", "error")
        else:
            u = User(name=name, register_no=reg, email=email, role="student")
            u.set_password(password)
            db.session.add(u); db.session.commit()
            flash("Student account added.", "success")
        return redirect(url_for("students"))
    return render_template("students.html", students=User.query.filter_by(role="student").order_by(User.name).all())

@app.route("/staff/students/<int:uid>/delete", methods=["POST"])
@staff_only
def delete_student(uid):
    u = User.query.filter_by(id=uid, role="student").first_or_404()
    Attendance.query.filter_by(student_id=uid).delete()
    Submission.query.filter_by(student_id=uid).delete()
    db.session.delete(u); db.session.commit()
    flash("Student deleted.", "success")
    return redirect(url_for("students"))

@app.route("/staff/attendance", methods=["GET", "POST"])
@staff_only
def attendance():
    chosen = request.values.get("attendance_date", date.today().isoformat())
    day = date.fromisoformat(chosen)
    students = User.query.filter_by(role="student").order_by(User.name).all()
    if request.method == "POST":
        for student in students:
            status = request.form.get(f"status_{student.id}")
            if status not in {"Present", "Absent", "Leave"}:
                continue
            rec = Attendance.query.filter_by(student_id=student.id, attendance_date=day).first()
            if rec: rec.status = status
            else: db.session.add(Attendance(student_id=student.id, attendance_date=day, status=status))
        db.session.commit()
        flash("Attendance saved.", "success")
        return redirect(url_for("attendance", attendance_date=chosen))
    records = {r.student_id: r.status for r in Attendance.query.filter_by(attendance_date=day).all()}
    return render_template("attendance.html", students=students, chosen=chosen, records=records)

@app.route("/staff/assignments", methods=["GET", "POST"])
@staff_only
def assignments():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        deadline_raw = request.form.get("deadline", "")
        if not title or not deadline_raw:
            flash("Title and deadline are required.", "error")
        else:
            db.session.add(Assignment(title=title, description=request.form.get("description", "").strip(),
                                      deadline=datetime.fromisoformat(deadline_raw)))
            db.session.commit()
            flash("Assignment published.", "success")
        return redirect(url_for("assignments"))
    return render_template("assignments.html", assignments=Assignment.query.order_by(Assignment.deadline.desc()).all())

@app.route("/assignments/<int:aid>/submit", methods=["POST"])
@login_required
def submit_assignment(aid):
    if current_user.role != "student": abort(403)
    assignment = Assignment.query.get_or_404(aid)
    upload = request.files.get("file")
    if datetime.now() > assignment.deadline:
        flash("Assignment deadline has passed.", "error")
    elif not upload or not upload.filename or not allowed_file(upload.filename):
        flash("Choose a supported file (PDF, DOC/DOCX, PPT/PPTX or image).", "error")
    elif Submission.query.filter_by(assignment_id=aid, student_id=current_user.id).first():
        flash("You have already submitted this assignment.", "error")
    else:
        safe = secure_filename(upload.filename)
        stored = f"s{current_user.id}_a{aid}_{int(datetime.now().timestamp())}_{safe}"
        upload.save(os.path.join(UPLOADS, stored))
        db.session.add(Submission(assignment_id=aid, student_id=current_user.id, filename=stored))
        db.session.commit()
        flash("Assignment submitted successfully.", "success")
    return redirect(url_for("dashboard"))

@app.route("/staff/submissions", methods=["GET"])
@staff_only
def submissions():
    return render_template("submissions.html", submissions=Submission.query.order_by(Submission.submitted_at.desc()).all())

@app.route("/staff/submissions/<int:sid>/review", methods=["POST"])
@staff_only
def review(sid):
    sub = Submission.query.get_or_404(sid)
    raw_marks = request.form.get("marks", "").strip()
    try:
        sub.marks = float(raw_marks) if raw_marks else None
    except ValueError:
        flash("Marks must be a number.", "error")
        return redirect(url_for("submissions"))
    sub.feedback = request.form.get("feedback", "").strip()
    db.session.commit()
    flash("Review saved.", "success")
    return redirect(url_for("submissions"))

@app.route("/exams", methods=["GET", "POST"])
@login_required
def exams():
    if request.method == "POST":
        if current_user.role != "staff": abort(403)
        subject = request.form.get("subject", "").strip()
        exam_day = date.fromisoformat(request.form["exam_date"])
        start = time.fromisoformat(request.form["start_time"])
        end = time.fromisoformat(request.form["end_time"])
        if not subject or end <= start:
            flash("Enter a subject and a valid time range.", "error")
        else:
            db.session.add(Exam(subject=subject, exam_date=exam_day, start_time=start,
                                end_time=end, venue=request.form.get("venue", "").strip()))
            db.session.commit()
            flash("Exam timetable updated.", "success")
        return redirect(url_for("exams"))
    return render_template("exams.html", exams=Exam.query.order_by(Exam.exam_date.asc()).all())

@app.route("/exams/<int:eid>/delete", methods=["POST"])
@staff_only
def delete_exam(eid):
    exam = Exam.query.get_or_404(eid)
    db.session.delete(exam); db.session.commit()
    flash("Exam deleted.", "success")
    return redirect(url_for("exams"))

@app.route("/staff/announcements", methods=["GET", "POST"])
@staff_only
def announcements():
    if request.method == "POST":
        title, body = request.form.get("title", "").strip(), request.form.get("body", "").strip()
        if title and body:
            db.session.add(Announcement(title=title, body=body)); db.session.commit()
            flash("Announcement published.", "success")
        else: flash("Enter title and message.", "error")
        return redirect(url_for("announcements"))
    return render_template("announcements.html", announcements=Announcement.query.order_by(Announcement.created_at.desc()).all())

@app.route("/materials", methods=["GET", "POST"])
@login_required
def materials():
    if request.method == "POST":
        if current_user.role != "staff": abort(403)
        upload = request.files.get("file")
        title = request.form.get("title", "").strip()
        if not title or not upload or not upload.filename or not allowed_file(upload.filename):
            flash("Enter a title and choose a supported file.", "error")
        else:
            stored = f"material_{int(datetime.now().timestamp())}_{secure_filename(upload.filename)}"
            upload.save(os.path.join(UPLOADS, stored))
            db.session.add(Material(title=title, filename=stored)); db.session.commit()
            flash("Material uploaded.", "success")
        return redirect(url_for("materials"))
    return render_template("materials.html", materials=Material.query.order_by(Material.uploaded_at.desc()).all())

@app.route("/files/<path:filename>")
@login_required
def download_file(filename):
    material = Material.query.filter_by(filename=filename).first()
    submission = Submission.query.filter_by(filename=filename).first()
    if not material and not submission: abort(404)
    if submission and current_user.role != "staff" and submission.student_id != current_user.id: abort(403)
    return send_from_directory(UPLOADS, filename, as_attachment=True)

@app.route("/profile")
@login_required
def profile():
    attendance_rows = Attendance.query.filter_by(student_id=current_user.id).order_by(Attendance.attendance_date.desc()).limit(30).all() if current_user.role == "student" else []
    submissions_rows = Submission.query.filter_by(student_id=current_user.id).all() if current_user.role == "student" else []
    return render_template("profile.html", attendance_rows=attendance_rows, submissions_rows=submissions_rows)

@app.errorhandler(403)
def forbidden(_):
    return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

@app.errorhandler(404)
def missing(_):
    return render_template("error.html", code=404, message="The page or record was not found."), 404

@app.cli.command("migrate-student-profile")
def migrate_student_profile():
    columns = {
        "date_of_birth": "VARCHAR(20)",
        "gender": "VARCHAR(20)",
        "aadhaar_last4": "VARCHAR(4)",
        "mobile": "VARCHAR(15)",
        "guardian_name": "VARCHAR(120)",
        "guardian_mobile": "VARCHAR(15)",
        "address": "TEXT",
        "blood_group": "VARCHAR(10)",
        "photo_filename": "VARCHAR(255)",
        "college_name": "VARCHAR(160)",
        "department": "VARCHAR(120)",
        "year": "VARCHAR(30)",
        "semester": "VARCHAR(30)",
        "admission_no": "VARCHAR(40)"
    }

    with db.engine.begin() as connection:
        existing = {
            row[1] for row in
            connection.exec_driver_sql("PRAGMA table_info(user)").fetchall()
        }

        for column, data_type in columns.items():
            if column not in existing:
                connection.exec_driver_sql(
                    f'ALTER TABLE user ADD COLUMN "{column}" {data_type}'
                )

    print("Student profile database updated successfully!")

@app.cli.command("init-db")
def init_db():
    db.create_all()
    if not User.query.filter_by(email="staff@classroom.local").first():
        staff = User(name="Demo Staff", email="staff@classroom.local", role="staff")
        staff.set_password("Staff@123")
        db.session.add(staff)
    if not User.query.filter_by(email="student@classroom.local").first():
        student = User(name="Demo Student", register_no="BCS001", email="student@classroom.local", role="student")
        student.set_password("Student@123")
        db.session.add(student)
    db.session.commit()
    print("Database ready. Demo staff: staff@classroom.local / Staff@123")
    print("Demo student: student@classroom.local / Student@123")
    def ensure_database():
    with app.app_context():
        db.create_all()

        if not User.query.filter_by(email="staff@classroom.local").first():
            staff = User(
                name="Demo Staff",
                email="staff@classroom.local",
                role="staff"
            )
            staff.set_password("Staff@123")
            db.session.add(staff)

        if not User.query.filter_by(email="student@classroom.local").first():
            student = User(
                name="Demo Student",
                register_no="BCS001",
                email="student@classroom.local",
                role="student"
            )
            student.set_password("Student@123")
            db.session.add(student)

        db.session.commit()


ensure_database()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
