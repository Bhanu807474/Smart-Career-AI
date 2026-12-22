import os

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, make_response
)

from werkzeug.security import generate_password_hash, check_password_hash
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from functools import wraps
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from analyzer import analyze_skills, get_recommendations

from database import (
    create_database,
    register_user,
    get_user_by_email,
    save_analysis,
    get_analysis_history,
    delete_analysis,
    get_dashboard_stats,
    update_password,
    update_user_profile
)


app = Flask(__name__)

# Secure secret key for local and production environments
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "development_secret_key"
)

create_database()

serializer = URLSafeTimedSerializer(app.secret_key)


# LOGIN REQUIRED DECORATOR
def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please login first!")
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# HOME PAGE
@app.route("/")
def home():

    return render_template("index.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        success = register_user(name, email, hashed_password)

        if success:
            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        flash("Email already exists!")

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        user = get_user_by_email(email)

        if user and check_password_hash(user[3], password):

            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["user_email"] = user[2]

            flash("Login successful!")

            return redirect(url_for("dashboard"))

        flash("Invalid email or password!")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out successfully!")

    return redirect(url_for("login"))


# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():

    stats = get_dashboard_stats(session["user_id"])

    history = get_analysis_history(session["user_id"])

    return render_template(
        "dashboard.html",
        stats=stats,
        history=history
    )


# PROFILE
@app.route("/profile")
@login_required
def profile():

    return render_template(
        "profile.html",
        user_name=session["user_name"],
        user_email=session["user_email"]
    )


# EDIT PROFILE
@app.route("/edit-profile", methods=["GET", "POST"])
@login_required
def edit_profile():

    if request.method == "POST":

        name = request.form["name"].strip()
        email = request.form["email"].strip()

        if not name or not email:
            flash("All fields are required!")

        else:

            success = update_user_profile(
                session["user_id"],
                name,
                email
            )

            if success:

                session["user_name"] = name
                session["user_email"] = email

                flash("Profile updated successfully!")

                return redirect(url_for("profile"))

            flash("Email already exists!")

    return render_template(
        "edit_profile.html",
        user_name=session["user_name"],
        user_email=session["user_email"]
    )


# ANALYZE SKILLS
@app.route("/analyze", methods=["POST"])
@login_required
def analyze():

    candidate_skills = request.form["candidate_skills"]
    job_description = request.form["job_description"]

    matched_skills, missing_skills, percentage = analyze_skills(
        candidate_skills,
        job_description
    )

    recommendations = get_recommendations(missing_skills)

    save_analysis(
        candidate_skills,
        job_description,
        percentage,
        session["user_id"]
    )

    return render_template(
        "result.html",
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        percentage=percentage,
        recommendations=recommendations
    )


# ANALYSIS HISTORY
@app.route("/history")
@login_required
def history():

    records = get_analysis_history(session["user_id"])

    return render_template(
        "history.html",
        history=records
    )


# DELETE ANALYSIS
@app.route("/delete/<int:analysis_id>", methods=["POST"])
@login_required
def delete(analysis_id):

    delete_analysis(
        analysis_id,
        session["user_id"]
    )

    flash("Analysis deleted successfully!")

    return redirect(url_for("history"))


# DOWNLOAD PDF REPORT
@app.route("/download-report", methods=["POST"])
@login_required
def download_report():

    percentage = request.form["percentage"]
    matched = request.form["matched_skills"]
    missing = request.form["missing_skills"]
    recommendations = request.form["recommendations"]

    buffer = BytesIO()

    pdf = SimpleDocTemplate(
        buffer,
        pagesize=A4
    )

    styles = getSampleStyleSheet()

    content = []

    content.append(
        Paragraph("Smart Career AI Report", styles["Title"])
    )

    content.append(Spacer(1, 20))

    content.append(
        Paragraph(
            f"Candidate Name: {escape(session['user_name'])}",
            styles["Normal"]
        )
    )

    content.append(
        Paragraph(
            f"Job Readiness Score: {escape(percentage)}%",
            styles["Heading2"]
        )
    )

    content.append(Spacer(1, 15))

    content.append(
        Paragraph("Matched Skills", styles["Heading2"])
    )

    content.append(
        Paragraph(escape(matched or "None"), styles["Normal"])
    )

    content.append(Spacer(1, 15))

    content.append(
        Paragraph("Missing Skills", styles["Heading2"])
    )

    content.append(
        Paragraph(escape(missing or "None"), styles["Normal"])
    )

    content.append(Spacer(1, 15))

    content.append(
        Paragraph("Recommendations", styles["Heading2"])
    )

    content.append(
        Paragraph(escape(recommendations or "None"), styles["Normal"])
    )

    pdf.build(content)

    buffer.seek(0)

    response = make_response(buffer.getvalue())

    response.headers["Content-Type"] = "application/pdf"

    response.headers["Content-Disposition"] = (
        "attachment; filename=Smart_Career_AI_Report.pdf"
    )

    return response


# CHANGE PASSWORD
@app.route("/change-password", methods=["GET", "POST"])
@login_required
def change_password():

    if request.method == "POST":

        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        user = get_user_by_email(session["user_email"])

        if not check_password_hash(user[3], current_password):

            flash("Current password is incorrect!")

        elif new_password != confirm_password:

            flash("New passwords do not match!")

        else:

            hashed_password = generate_password_hash(new_password)

            update_password(
                session["user_id"],
                hashed_password
            )

            flash("Password changed successfully!")

            return redirect(url_for("dashboard"))

    return render_template("change_password.html")


# FORGOT PASSWORD
@app.route("/forgot-password", methods=["GET", "POST"])
def forgot_password():

    if request.method == "POST":

        email = request.form["email"]

        user = get_user_by_email(email)

        if user:

            token = serializer.dumps(
                email,
                salt="password-reset"
            )

            reset_url = url_for(
                "reset_password",
                token=token,
                _external=True
            )

            print("PASSWORD RESET LINK:", reset_url)

        flash(
            "If the account exists, a reset link has been generated. "
            "Check the application terminal."
        )

    return render_template("forgot_password.html")


# RESET PASSWORD
@app.route("/reset-password/<token>", methods=["GET", "POST"])
def reset_password(token):

    try:

        email = serializer.loads(
            token,
            salt="password-reset",
            max_age=1800
        )

    except (BadSignature, SignatureExpired):

        flash("Reset link is invalid or expired!")

        return redirect(url_for("forgot_password"))

    if request.method == "POST":

        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:

            flash("Passwords do not match!")

        else:

            user = get_user_by_email(email)

            if user:

                hashed_password = generate_password_hash(new_password)

                update_password(
                    user[0],
                    hashed_password
                )

                flash("Password reset successful!")

                return redirect(url_for("login"))

    return render_template("reset_password.html")


# RUN APPLICATION
if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )