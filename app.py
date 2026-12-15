import hashlib
import os
import secrets
from datetime import date
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

from database import connect_database, create_tables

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
    return render_template("signup.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    conn = connect_database()
    counts = {
        "residents": conn.execute("SELECT COUNT(*) FROM residents").fetchone()[0],
        "households": conn.execute("SELECT COUNT(*) FROM households").fetchone()[0],
        "seniors": conn.execute("SELECT COUNT(*) FROM residents WHERE age >= 60").fetchone()[0],
        "pending": conn.execute("SELECT COUNT(*) FROM users WHERE status = 'Pending'").fetchone()[0],
    }
    residents = conn.execute(
        "SELECT resident_id, first_name, last_name, sex, age, resident_status "
        "FROM residents ORDER BY resident_id DESC LIMIT 8"
    ).fetchall()
    conn.close()
    return render_template("dashboard.html", counts=counts, residents=residents)


@app.route("/residents", methods=["GET", "POST"])
@login_required
def residents():
    conn = connect_database()
    if request.method == "POST":
        household_id = request.form.get("household_id")
        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        dob = request.form.get("date_of_birth") or None
        age = None
        if dob:
            try:
                born = date.fromisoformat(dob)
                today = date.today()
                age = today.year - born.year - ((today.month, today.day) < (born.month, born.day))
            except ValueError:
                pass
        if not household_id or not first_name or not last_name:
            flash("Household, first name, and last name are required.", "error")
        else:
            conn.execute(
                "INSERT INTO residents "
                "(household_id, first_name, middle_name, last_name, suffix, sex, date_of_birth, "
                "age, civil_status, nationality, religion, occupation, contact_number, email, "
                "resident_status, date_registered, created_by) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    household_id, first_name, request.form.get("middle_name") or None,
                    last_name, request.form.get("suffix") or None, request.form.get("sex") or None,
                    dob, age, request.form.get("civil_status") or None,
                    request.form.get("nationality") or None, request.form.get("religion") or None,
                    request.form.get("occupation") or None, request.form.get("contact_number") or None,
                    request.form.get("email") or None, request.form.get("resident_status") or "Active",
                    request.form.get("date_registered") or date.today().isoformat(), session["user_id"],
                ),
            )
            conn.commit()
            flash("Resident record added.", "success")

    records = conn.execute(
        "SELECT r.resident_id, r.first_name, r.middle_name, r.last_name, r.sex, r.age, "
        "r.resident_status, h.household_number FROM residents r "
        "LEFT JOIN households h ON h.household_id = r.household_id "
        "ORDER BY r.resident_id DESC"
    ).fetchall()
    households = conn.execute(
        "SELECT household_id, household_number FROM households ORDER BY household_number"
    ).fetchall()
    conn.close()
    return render_template("residents.html", residents=records, households=households)


@app.route("/residents/<int:resident_id>/delete", methods=["POST"])
@login_required
def delete_resident(resident_id):
    conn = connect_database()
    conn.execute("DELETE FROM residents WHERE resident_id = ?", (resident_id,))
    conn.commit()
    conn.close()
    flash("Resident record deleted.", "success")
    return redirect(url_for("residents"))


@app.route("/households", methods=["GET", "POST"])
@login_required
def households():
    conn = connect_database()
    if request.method == "POST":
        number = request.form.get("household_number", "").strip()
        if not number:
            flash("Household number is required.", "error")
        else:
            try:
                conn.execute(
                    "INSERT INTO households "
                    "(household_number, sitio_purok, street, barangay, municipality, province) "
                    "VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        number, request.form.get("sitio_purok") or None,
                        request.form.get("street") or None,
                        request.form.get("barangay") or "Balbagon",
                        request.form.get("municipality") or None,
                        request.form.get("province") or None,
                    ),
                )
                conn.commit()
                flash("Household added.", "success")
            except Exception:
                flash("Household number already exists.", "error")

    records = conn.execute(
        "SELECT household_id, household_number, sitio_purok, street, barangay, municipality, province "
        "FROM households ORDER BY household_id DESC"
    ).fetchall()
    conn.close()
    return render_template("households.html", households=records)


@app.route("/households/<int:household_id>/delete", methods=["POST"])
@login_required
def delete_household(household_id):
    conn = connect_database()
    conn.execute("DELETE FROM households WHERE household_id = ?", (household_id,))
    conn.commit()
    conn.close()
    flash("Household deleted.", "success")
    return redirect(url_for("households"))


@app.route("/users", methods=["GET", "POST"])
@login_required
@admin_required
def users():
    conn = connect_database()
    if request.method == "POST":
        user_id = request.form.get("user_id")
        status = request.form.get("status")
        if user_id and status in {"Approved", "Rejected", "Pending"}:
            conn.execute("UPDATE users SET status = ? WHERE user_id = ?", (status, user_id))
            conn.commit()
            flash("Account status updated.", "success")
    records = conn.execute(
        "SELECT user_id, first_name, middle_name, last_name, username, user_type, status "
        "FROM users ORDER BY user_id DESC"
    ).fetchall()
    conn.close()
    return render_template("users.html", users=records)


@app.route("/users/<int:user_id>/delete", methods=["POST"])
@login_required
@admin_required
def delete_user(user_id):
    conn = connect_database()
    conn.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()
    flash("User deleted.", "success")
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
    return render_template("reports.html", data=data)


if __name__ == "__main__":
    create_tables()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
