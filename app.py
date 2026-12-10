import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, initialize_database

app = Flask(__name__)

# Secret key is used by Flask to sign session cookies securely.
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change_this_secret_key_for_production")


@app.after_request
def add_no_cache_headers(response):
    """
    Prevent the browser from caching protected pages so that clicking
    the Back button after logging out does not display stale dashboard data.
    """
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


# ---------------------------------------------------------
# Home Route
# ---------------------------------------------------------
@app.route("/")
def home():
    # If the user is already logged in, send them to the dashboard.
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


# ---------------------------------------------------------
# User Registration Route
# ---------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    # Logged-in users do not need to register again.
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        # Read form inputs sent from register.html
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # 1. Validate that all fields are filled
        if not full_name or not email or not password or not confirm_password:
            flash("All fields are required.", "error")
            return render_template("register.html", full_name=full_name, email=email)

        # 2. Basic email format check
        if "@" not in email or "." not in email:
            flash("Please enter a valid email address.", "error")
            return render_template("register.html", full_name=full_name, email=email)

        # 3. Password length and match validation
        if len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
            return render_template("register.html", full_name=full_name, email=email)

        if password != confirm_password:
            flash("Passwords do not match.", "error")
            return render_template("register.html", full_name=full_name, email=email)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # 4. Check if the email already exists in the users table
            cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
            existing_user = cursor.fetchone()

            if existing_user:
                flash("An account with this email already exists. Please log in.", "error")
                return render_template("register.html", full_name=full_name, email=email)

            # 5. Hash the password securely before saving it
            hashed_password = generate_password_hash(password)

            # 6. Insert the new user into PostgreSQL using parameterized queries
            cursor.execute(
                "INSERT INTO users (full_name, email, password) VALUES (?, ?, ?)",
                (full_name, email, hashed_password),
            )
            conn.commit()

            flash("Registration successful! Please log in.", "success")
            return redirect(url_for("login"))

        finally:
            cursor.close()
            conn.close()

    return render_template("register.html")


# ---------------------------------------------------------
# User Login Route
# ---------------------------------------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter both email and password.", "error")
            return render_template("login.html", email=email)

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Fetch user record by email
            cursor.execute(
                "SELECT id, full_name, email, password FROM users WHERE email = ?",
                (email,),
            )
            user = cursor.fetchone()

            # user[0] = id, user[1] = full_name, user[2] = email, user[3] = hashed password
            if user and check_password_hash(user[3], password):
                # Save user details in Flask session to keep them logged in
                session["user_id"] = user[0]
                session["full_name"] = user[1]
                flash(f"Welcome back, {user[1]}!", "success")
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid email or password.", "error")
                return render_template("login.html", email=email)

        finally:
            cursor.close()
            conn.close()

    return render_template("login.html")


# ---------------------------------------------------------
# Dashboard Route (Read Student Records)
# ---------------------------------------------------------
@app.route("/dashboard")
def dashboard():
    # Protect route: redirect to login if user is not authenticated
    if "user_id" not in session:
        flash("Please log in to view your dashboard.", "error")
        return redirect(url_for("login"))

    current_user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Fetch ONLY the students created by the currently logged-in user
        cursor.execute(
            """
            SELECT id, student_name, email, mobile, course, address
            FROM students
            WHERE user_id = ?
            ORDER BY id DESC
            """,
            (current_user_id,),
        )
        students = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()

    return render_template(
        "dashboard.html",
        full_name=session.get("full_name"),
        students=students,
    )


# ---------------------------------------------------------
# Add Student Route (Create)
# ---------------------------------------------------------
@app.route("/add_student", methods=["GET", "POST"])
def add_student():
    if "user_id" not in session:
        flash("Please log in to add a student.", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        student_name = request.form.get("student_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        mobile = request.form.get("mobile", "").strip()
        course = request.form.get("course", "").strip()
        address = request.form.get("address", "").strip()

        if not student_name or not email or not mobile or not course or not address:
            flash("Please fill in all student details.", "error")
            return render_template(
                "add_student.html",
                student_name=student_name,
                email=email,
                mobile=mobile,
                course=course,
                address=address,
            )

        conn = get_db_connection()
        cursor = conn.cursor()

        try:
            # Associate the new student record with the logged-in user's ID
            cursor.execute(
                """
                INSERT INTO students (student_name, email, mobile, course, address, user_id)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (student_name, email, mobile, course, address, session["user_id"]),
            )
            conn.commit()
            flash("Student record added successfully!", "success")
            return redirect(url_for("dashboard"))
        finally:
            cursor.close()
            conn.close()

    return render_template("add_student.html")


# ---------------------------------------------------------
# Edit Student Route (Update)
# ---------------------------------------------------------
@app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
def edit_student(student_id):
    if "user_id" not in session:
        flash("Please log in to edit student records.", "error")
        return redirect(url_for("login"))

    current_user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Security check: ensure the student exists AND belongs to the logged-in user
        cursor.execute(
            """
            SELECT id, student_name, email, mobile, course, address
            FROM students
            WHERE id = ? AND user_id = ?
            """,
            (student_id, current_user_id),
        )
        student = cursor.fetchone()

        if not student:
            flash("Student record not found or access denied.", "error")
            return redirect(url_for("dashboard"))

        if request.method == "POST":
            student_name = request.form.get("student_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            mobile = request.form.get("mobile", "").strip()
            course = request.form.get("course", "").strip()
            address = request.form.get("address", "").strip()

            if not student_name or not email or not mobile or not course or not address:
                flash("All fields are required.", "error")
                return render_template(
                    "edit_student.html",
                    student=(student_id, student_name, email, mobile, course, address),
                )

            # Update only if both id and user_id match
            cursor.execute(
                """
                UPDATE students
                SET student_name = ?, email = ?, mobile = ?, course = ?, address = ?
                WHERE id = ? AND user_id = ?
                """,
                (student_name, email, mobile, course, address, student_id, current_user_id),
            )
            conn.commit()
            flash("Student record updated successfully!", "success")
            return redirect(url_for("dashboard"))

        return render_template("edit_student.html", student=student)

    finally:
        cursor.close()
        conn.close()


# ---------------------------------------------------------
# Delete Student Route (Delete)
# ---------------------------------------------------------
@app.route("/delete_student/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    if "user_id" not in session:
        flash("Please log in to delete student records.", "error")
        return redirect(url_for("login"))

    current_user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()

    try:
        # Delete ONLY if the student belongs to the logged-in user
        cursor.execute(
            "DELETE FROM students WHERE id = ? AND user_id = ?",
            (student_id, current_user_id),
        )
        conn.commit()

        if cursor.rowcount == 0:
            flash("Student record not found or access denied.", "error")
        else:
            flash("Student record deleted successfully.", "success")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("dashboard"))


# ---------------------------------------------------------
# Logout Route
# ---------------------------------------------------------
@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


if __name__ == "__main__":
    initialize_database()
    app.run(debug=True, port=5001)
