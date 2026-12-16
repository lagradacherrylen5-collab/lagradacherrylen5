import hashlib
import os
import secrets
import sqlite3
from datetime import date
from functools import wraps
from io import BytesIO

from flask import Flask, flash, redirect, render_template, request, send_file, session, url_for

from database import connect_database, create_tables
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(32))


def hash_password(password):
    salt = secrets.token_hex(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 600000
    ).hex()
    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")
        candidate = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt.encode("utf-8"), 600000
        ).hex()
        return candidate == original_hash
    except (AttributeError, ValueError):
        return False


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if session.get("user_type") != "Admin":
            flash("Administrator access is required.", "error")
            return redirect(url_for("dashboard"))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def initialize_database():
    create_tables()
    admin_username = os.environ.get("BALBAGON_ADMIN_USERNAME")
    admin_password = os.environ.get("BALBAGON_ADMIN_PASSWORD")
    if admin_username and admin_password:
        conn = connect_database()
        if not conn.execute(
            "SELECT 1 FROM users WHERE user_type = 'Admin' LIMIT 1"
        ).fetchone():
            conn.execute(
                "INSERT INTO users "
                "(first_name, middle_name, last_name, username, password_hash, user_type, status) "
                "VALUES (?, NULL, ?, ?, ?, 'Admin', 'Approved')",
                ("Administrator", "Account", admin_username, hash_password(admin_password)),
            )
            conn.commit()
        conn.close()


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = connect_database()
        user = conn.execute(
            "SELECT user_id, first_name, username, password_hash, user_type, status "
            "FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        conn.close()

        if user is None or not verify_password(password, user[3]):
            flash("Incorrect username or password.", "error")
        elif user[5] != "Approved":
            flash("This account is pending approval or has been rejected.", "error")
        else:
            session.update(
                user_id=user[0],
                first_name=user[1],
                username=user[2],
                user_type=user[4],
            )
            return redirect(url_for("dashboard"))
    return render_template("login.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        first_name = request.form.get("first_name", "").strip()
        middle_name = request.form.get("middle_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")

        if not first_name or not last_name or len(username) < 4 or len(password) < 8:
            flash("Complete all required fields; use at least 8 characters for the password.", "error")
        elif password != confirm:
            flash("Passwords do not match.", "error")
        else:
            conn = connect_database()
            if conn.execute("SELECT 1 FROM users WHERE username = ?", (username,)).fetchone():
                conn.close()
                flash("This username is already registered.", "error")
            else:
                is_first_account = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None
                conn.execute(
                    "INSERT INTO users "
                    "(first_name, middle_name, last_name, username, password_hash, user_type, status) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        first_name,
                        middle_name or None,
                        last_name,
                        username,
                        hash_password(password),
                        "Admin" if is_first_account else "Staff",
                        "Approved" if is_first_account else "Pending",
                    ),
                )
                conn.commit()
                conn.close()
                if is_first_account:
                    flash("Your administrator account was created.", "success")
                else:
                    flash("Registration submitted. Wait for administrator approval.", "success")
                return redirect(url_for("login"))
    conn = connect_database()
    is_first_account = conn.execute("SELECT 1 FROM users LIMIT 1").fetchone() is None
    conn.close()
    return render_template(
        "signup.html",
        account_type="Administrator" if is_first_account else "Staff",
    )


@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = connect_database()
    current_year = date.today().year
    counts = {
        "residents": conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0],
        "households": conn.execute("SELECT COUNT(*) FROM households").fetchone()[0],
        "seniors": conn.execute("SELECT COUNT(*) FROM residents WHERE age >= 60").fetchone()[0],
        "pending": conn.execute("SELECT COUNT(*) FROM users WHERE status = 'Pending'").fetchone()[0],
    }
    monthly_data = [0] * 12
    monthly_rows = conn.execute(
        "SELECT CAST(strftime('%m', date_registered) AS INTEGER), COUNT(*) "
        "FROM residents WHERE strftime('%Y', date_registered) = ? "
        "GROUP BY strftime('%m', date_registered)",
        (str(current_year),),
    ).fetchall()
    for month, count in monthly_rows:
        if month and 1 <= month <= 12:
            monthly_data[month - 1] = count

    gender_rows = conn.execute(
        "SELECT sex, COUNT(*) FROM residents "
        "WHERE sex IS NOT NULL AND TRIM(sex) != '' GROUP BY sex"
    ).fetchall()
    gender_counts = {str(sex).strip().lower(): count for sex, count in gender_rows}
    gender_total = sum(gender_counts.values())
    male_percent = round(gender_counts.get("male", 0) * 100 / gender_total) if gender_total else 0
    female_percent_end = (
        round(
            (gender_counts.get("male", 0) + gender_counts.get("female", 0))
            * 100 / gender_total
        )
        if gender_total else 0
    )

    age_rows = conn.execute(
        "SELECT CASE "
        "WHEN age < 13 THEN 'Children' "
        "WHEN age BETWEEN 13 AND 19 THEN 'Teenagers' "
        "WHEN age BETWEEN 20 AND 59 THEN 'Adults' "
        "WHEN age >= 60 THEN 'Seniors' END, COUNT(*) "
        "FROM residents WHERE age IS NOT NULL GROUP BY 1"
    ).fetchall()
    age_counts = dict(age_rows)
    age_groups = [
        ("Children", age_counts.get("Children", 0)),
        ("Teenagers", age_counts.get("Teenagers", 0)),
        ("Adults", age_counts.get("Adults", 0)),
        ("Seniors", age_counts.get("Seniors", 0)),
    ]
    max_age_count = max((count for _, count in age_groups), default=0)

    month_labels = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
    max_monthly_count = max(monthly_data, default=0)
    monthly_points = [
        (
            28 + index * 62,
            160 - round(count * 125 / max_monthly_count) if max_monthly_count else 160,
            month_labels[index],
            count,
        )
        for index, count in enumerate(monthly_data)
    ]
    residents = conn.execute(
        "SELECT resident_id, first_name, last_name, sex, age, resident_status "
        "FROM residents ORDER BY resident_id DESC LIMIT 8"
    ).fetchall()
    conn.close()
    return render_template(
        "dashboard.html",
        counts=counts,
        residents=residents,
        monthly_points=monthly_points,
        current_year=current_year,
        gender_counts=gender_counts,
        gender_total=gender_total,
        male_percent=male_percent,
        female_percent_end=female_percent_end,
        age_groups=age_groups,
        max_age_count=max_age_count,
    )


@app.route("/residents", methods=["GET", "POST"])
@login_required
def residents():
    conn = connect_database()
    if request.method == "POST":
        action = request.form.get("action", "add")
        resident_id = request.form.get("resident_id", type=int)
        household_id = request.form.get("household_id", type=int)
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        dob = request.form.get("date_of_birth") or None
        age = None
        valid_dob = True
        if dob:
            try:
                born = date.fromisoformat(dob)
                if born > date.today():
                    valid_dob = False
                else:
                    today = date.today()
                    age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
            except ValueError:
                valid_dob = False

        if action == "delete" and resident_id:
            try:
                conn.execute("DELETE FROM residents WHERE resident_id = ?", (resident_id,))
                conn.commit()
                flash("Resident record deleted.", "success")
            except sqlite3.IntegrityError:
                flash("This resident cannot be deleted while supporting documents are attached.", "error")
        elif not household_id or not first_name or not last_name:
            flash("Household, first name, and last name are required.", "error")
        elif not conn.execute(
            "SELECT 1 FROM households WHERE household_id = ?", (household_id,)
        ).fetchone():
            flash("Select a valid household.", "error")
        elif not valid_dob:
            flash("Enter a valid date of birth that is not in the future.", "error")
        else:
            values = (
                household_id,
                first_name,
                request.form.get("middle_name", "").strip() or None,
                last_name,
                request.form.get("suffix", "").strip() or None,
                request.form.get("sex") or None,
                dob,
                age,
                request.form.get("civil_status") or None,
                request.form.get("nationality", "").strip() or None,
                request.form.get("religion", "").strip() or None,
                request.form.get("occupation", "").strip() or None,
                request.form.get("contact_number", "").strip() or None,
                request.form.get("email", "").strip() or None,
                request.form.get("resident_status") or "Active",
                request.form.get("date_registered") or date.today().isoformat(),
            )
            if action == "update" and resident_id:
                conn.execute(
                    "UPDATE residents SET household_id = ?, first_name = ?, middle_name = ?, "
                    "last_name = ?, suffix = ?, sex = ?, date_of_birth = ?, age = ?, "
                    "civil_status = ?, nationality = ?, religion = ?, occupation = ?, "
                    "contact_number = ?, email = ?, resident_status = ?, date_registered = ? "
                    "WHERE resident_id = ?",
                    values + (resident_id,),
                )
                flash("Resident record updated.", "success")
            elif action == "add":
                conn.execute(
                    "INSERT INTO residents "
                    "(household_id, first_name, middle_name, last_name, suffix, sex, date_of_birth, "
                    "age, civil_status, nationality, religion, occupation, contact_number, email, "
                    "resident_status, date_registered, created_by) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    values + (session["user_id"],),
                )
                flash("Resident record added.", "success")
            else:
                flash("Choose a resident record before updating it.", "error")
            conn.commit()
        conn.close()
        return redirect(url_for("residents"))

    search = request.args.get("q", "").strip()
    query = (
        "SELECT r.resident_id, h.household_number, r.first_name, r.middle_name, r.last_name, "
        "r.sex, r.age, r.civil_status, r.contact_number, r.resident_status "
        "FROM residents r LEFT JOIN households h ON h.household_id = r.household_id"
    )
    parameters = ()
    if search:
        query += (
            " WHERE r.first_name LIKE ? OR r.middle_name LIKE ? OR r.last_name LIKE ? "
            "OR h.household_number LIKE ? OR r.contact_number LIKE ?"
        )
        pattern = "%" + search + "%"
        parameters = (pattern, pattern, pattern, pattern, pattern)
    records = conn.execute(query + " ORDER BY r.resident_id DESC", parameters).fetchall()
    households = conn.execute(
        "SELECT household_id, household_number FROM households ORDER BY household_number"
    ).fetchall()
    edit_id = request.args.get("edit", type=int)
    edit_resident = None
    if edit_id:
        row = conn.execute(
            "SELECT resident_id, household_id, first_name, middle_name, last_name, suffix, sex, "
            "date_of_birth, civil_status, nationality, religion, occupation, contact_number, "
            "email, resident_status, date_registered FROM residents WHERE resident_id = ?",
            (edit_id,),
        ).fetchone()
        if row:
            edit_resident = dict(zip(
                (
                    "resident_id", "household_id", "first_name", "middle_name", "last_name",
                    "suffix", "sex", "date_of_birth", "civil_status", "nationality",
                    "religion", "occupation", "contact_number", "email", "resident_status",
                    "date_registered",
                ),
                row,
            ))
    conn.close()
    return render_template(
        "residents.html",
        residents=records,
        households=households,
        edit_resident=edit_resident,
        search=search,
        today=date.today().isoformat(),
    )


@app.route("/residents/<int:resident_id>/delete", methods=["POST"])
@login_required
def delete_resident(resident_id):
    conn = connect_database()
    try:
        conn.execute("DELETE FROM residents WHERE resident_id = ?", (resident_id,))
        conn.commit()
        flash("Resident record deleted.", "success")
    except sqlite3.IntegrityError:
        flash("This resident cannot be deleted while supporting documents are attached.", "error")
    finally:
        conn.close()
    return redirect(url_for("residents"))


@app.route("/households", methods=["GET", "POST"])
@login_required
def households():
    conn = connect_database()
    if request.method == "POST":
        action = request.form.get("action", "add")
        household_id = request.form.get("household_id", type=int)
        number = request.form.get("household_number", "").strip() or None
        sitio_purok = request.form.get("sitio_purok", "").strip()
        street = request.form.get("street", "").strip()
        values = (
            number,
            sitio_purok or None,
            street or None,
            request.form.get("barangay", "").strip() or "Balbagon",
            request.form.get("municipality", "").strip() or None,
            request.form.get("province", "").strip() or None,
        )
        if action == "delete" and household_id:
            try:
                conn.execute("DELETE FROM households WHERE household_id = ?", (household_id,))
                conn.commit()
                flash("Household deleted.", "success")
            except sqlite3.IntegrityError:
                flash("This household cannot be deleted while it has resident records.", "error")
        elif not sitio_purok and not street:
            flash("Enter a sitio/purok or street for the household.", "error")
        elif action == "update" and household_id:
            try:
                conn.execute(
                    "UPDATE households SET household_number = ?, sitio_purok = ?, street = ?, "
                    "barangay = ?, municipality = ?, province = ? WHERE household_id = ?",
                    values + (household_id,),
                )
                conn.commit()
                flash("Household updated.", "success")
            except sqlite3.IntegrityError:
                flash("That household number is already in use.", "error")
        elif action == "add":
            try:
                conn.execute(
                    "INSERT INTO households "
                    "(household_number, sitio_purok, street, barangay, municipality, province) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    values,
                )
                conn.commit()
                flash("Household added.", "success")
            except sqlite3.IntegrityError:
                flash("That household number is already in use.", "error")
        else:
            flash("Choose a household record before updating it.", "error")
        conn.close()
        return redirect(url_for("households"))

    search = request.args.get("q", "").strip()
    query = (
        "SELECT household_id, household_number, sitio_purok, street, barangay, municipality, province "
        "FROM households"
    )
    parameters = ()
    if search:
        query += (
            " WHERE household_number LIKE ? OR sitio_purok LIKE ? OR street LIKE ? "
            "OR barangay LIKE ? OR municipality LIKE ? OR province LIKE ?"
        )
        pattern = "%" + search + "%"
        parameters = (pattern, pattern, pattern, pattern, pattern, pattern)
    records = conn.execute(query + " ORDER BY household_id DESC", parameters).fetchall()
    edit_id = request.args.get("edit", type=int)
    edit_household = None
    if edit_id:
        row = conn.execute(
            "SELECT household_id, household_number, sitio_purok, street, barangay, municipality, province "
            "FROM households WHERE household_id = ?",
            (edit_id,),
        ).fetchone()
        if row:
            edit_household = dict(zip(
                (
                    "household_id", "household_number", "sitio_purok", "street",
                    "barangay", "municipality", "province",
                ),
                row,
            ))
    conn.close()
    return render_template(
        "households.html",
        households=records,
        edit_household=edit_household,
        search=search,
    )


@app.route("/households/<int:household_id>/delete", methods=["POST"])
@login_required
def delete_household(household_id):
    conn = connect_database()
    try:
        conn.execute("DELETE FROM households WHERE household_id = ?", (household_id,))
        conn.commit()
        flash("Household deleted.", "success")
    except sqlite3.IntegrityError:
        flash("This household cannot be deleted while it has resident records.", "error")
    finally:
        conn.close()
    return redirect(url_for("households"))


@app.route("/users", methods=["GET", "POST"])
@login_required
@admin_required
def users():
    conn = connect_database()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create_admin":
            first_name = request.form.get("first_name", "").strip()
            middle_name = request.form.get("middle_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            confirm_password = request.form.get("confirm_password", "")

            if not first_name or not last_name or len(username) < 4 or len(password) < 8:
                flash(
                    "Complete all required fields; use at least 8 characters for the password.",
                    "error",
                )
            elif password != confirm_password:
                flash("Passwords do not match.", "error")
            elif conn.execute(
                "SELECT 1 FROM users WHERE username = ?", (username,)
            ).fetchone():
                flash("This username is already registered.", "error")
            else:
                conn.execute(
                    "INSERT INTO users "
                    "(first_name, middle_name, last_name, username, password_hash, user_type, status) "
                    "VALUES (?, ?, ?, ?, ?, 'Admin', 'Approved')",
                    (
                        first_name,
                        middle_name or None,
                        last_name,
                        username,
                        hash_password(password),
                    ),
                )
                conn.commit()
                flash("Administrator account created.", "success")
        else:
            user_id = request.form.get("user_id", type=int)
            status = request.form.get("status")
            if action == "approve":
                status = "Approved"
            elif action == "reject":
                status = "Rejected"
            if user_id and status in {"Approved", "Rejected", "Pending"}:
                if user_id == session["user_id"] and status != "Approved":
                    flash("You cannot suspend your own administrator account.", "error")
                else:
                    conn.execute(
                        "UPDATE users SET status = ? WHERE user_id = ?",
                        (status, user_id),
                    )
                    conn.commit()
                    flash("Account status updated.", "success")
        conn.close()
        return redirect(url_for("users"))

    user_counts = {
        "total": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "pending": conn.execute(
            "SELECT COUNT(*) FROM users WHERE status = 'Pending'"
        ).fetchone()[0],
        "approved": conn.execute(
            "SELECT COUNT(*) FROM users WHERE status = 'Approved'"
        ).fetchone()[0],
    }
    search = request.args.get("q", "").strip()
    query = (
        "SELECT user_id, first_name, middle_name, last_name, username, user_type, status "
        "FROM users"
    )
    parameters = ()
    if search:
        query += (
            " WHERE first_name LIKE ? OR middle_name LIKE ? OR last_name LIKE ? "
            "OR username LIKE ? OR user_type LIKE ? OR status LIKE ?"
        )
        pattern = "%" + search + "%"
        parameters = (pattern, pattern, pattern, pattern, pattern, pattern)
    records = conn.execute(
        query + " ORDER BY user_id DESC", parameters
    ).fetchall()
    conn.close()
    return render_template(
        "users.html",
        users=records,
        user_counts=user_counts,
        search=search,
    )


@app.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    conn = connect_database()
    try:
        if user_id == session["user_id"]:
            flash("You cannot delete your own administrator account.", "error")
        else:
            try:
                conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
                conn.commit()
                flash("User deleted.", "success")
            except sqlite3.IntegrityError:
                flash("This account cannot be deleted while activity records are linked to it.", "error")
    finally:
        conn.close()
    return redirect(url_for("users"))


@app.route("/reports")
@login_required
def reports():
    conn = connect_database()
    data = {
        "residents": conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0],
        "households": conn.execute("SELECT COUNT(*) FROM households").fetchone()[0],
        "seniors": conn.execute("SELECT COUNT(*) FROM residents WHERE age >= 60").fetchone()[0],
        "male": conn.execute("SELECT COUNT(*) FROM residents WHERE sex = 'Male'").fetchone()[0],
        "female": conn.execute("SELECT COUNT(*) FROM residents WHERE sex = 'Female'").fetchone()[0],
        "staff": conn.execute("SELECT COUNT(*) FROM users WHERE user_type = 'Staff'").fetchone()[0],
    }
    conn.close()

    report_types = ("Residents", "Households", "Seniors", "Gender Distribution", "Age Groups")
    report_type = request.args.get("type", "Residents")
    if report_type not in report_types:
        report_type = "Residents"
    search = request.args.get("q", "").strip()
    headers, rows = get_report_rows(report_type)
    if search:
        needle = search.casefold()
        rows = [
            row for row in rows
            if any(needle in str(value or "").casefold() for value in row)
        ]
    return render_template(
        "reports.html",
        data=data,
        report_types=report_types,
        report_type=report_type,
        report_headers=headers,
        report_rows=rows,
        search=search,
    )


def get_report_rows(report_type):
    conn = connect_database()
    if report_type == "Households":
        headers = ("Household No.", "Sitio / Purok", "Street", "Barangay", "Municipality", "Province")
        rows = conn.execute(
            "SELECT household_number, sitio_purok, street, barangay, municipality, province "
            "FROM households ORDER BY household_id"
        ).fetchall()
    elif report_type == "Seniors":
        headers = ("ID", "First Name", "Middle Name", "Last Name", "Age", "Contact", "Status")
        rows = conn.execute(
            "SELECT resident_id, first_name, middle_name, last_name, age, contact_number, resident_status "
            "FROM residents WHERE age >= 60 ORDER BY last_name, first_name"
        ).fetchall()
    elif report_type == "Gender Distribution":
        headers = ("Sex", "Resident Count")
        rows = conn.execute(
            "SELECT COALESCE(NULLIF(TRIM(sex), ''), 'Not specified'), COUNT(*) "
            "FROM residents GROUP BY 1 ORDER BY 1"
        ).fetchall()
    elif report_type == "Age Groups":
        headers = ("Age Group", "Resident Count")
        rows = conn.execute(
            "SELECT CASE "
            "WHEN age < 13 THEN 'Children' "
            "WHEN age BETWEEN 13 AND 19 THEN 'Teenagers' "
            "WHEN age BETWEEN 20 AND 59 THEN 'Adults' "
            "WHEN age >= 60 THEN 'Seniors' "
            "ELSE 'Not specified' END, COUNT(*) "
            "FROM residents GROUP BY 1 ORDER BY 1"
        ).fetchall()
    else:
        headers = (
            "ID", "First Name", "Middle Name", "Last Name", "Sex",
            "Age", "Civil Status", "Contact", "Date Registered",
        )
        rows = conn.execute(
            "SELECT resident_id, first_name, middle_name, last_name, sex, age, "
            "civil_status, contact_number, date_registered FROM residents "
            "ORDER BY last_name, first_name"
        ).fetchall()
    conn.close()
    return headers, rows


@app.route("/reports/export")
@login_required
def export_report():
    report_types = {"Residents", "Households", "Seniors", "Gender Distribution", "Age Groups"}
    report_type = request.args.get("type", "Residents")
    if report_type not in report_types:
        report_type = "Residents"
    search = request.args.get("q", "").strip()
    headers, rows = get_report_rows(report_type)
    if search:
        needle = search.casefold()
        rows = [
            row for row in rows
            if any(needle in str(value or "").casefold() for value in row)
        ]

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=24,
        leftMargin=24,
        topMargin=28,
        bottomMargin=28,
    )
    styles = getSampleStyleSheet()
    table_data = [headers] + [
        ["" if value is None else str(value) for value in row]
        for row in rows
    ]
    elements = [
        Paragraph("BALBAGON RESIDENT INFORMATION SYSTEM", styles["Title"]),
        Spacer(1, 8),
        Paragraph(report_type, styles["Heading2"]),
        Paragraph("Generated on: " + date.today().strftime("%B %d, %Y"), styles["Normal"]),
        Spacer(1, 14),
        Table(table_data, repeatRows=1),
    ]
    table = elements[-1]
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#6E0F2A")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E9DDE0")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FBF8F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    document.build(elements)
    buffer.seek(0)
    filename = report_type.lower().replace(" ", "_") + ".pdf"
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=filename)


if __name__ == "__main__":
    create_tables()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
