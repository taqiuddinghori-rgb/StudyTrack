from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from pymongo import MongoClient
from bson.objectid import ObjectId, InvalidId
from dotenv import load_dotenv
from datetime import datetime, timedelta
from functools import wraps
import bcrypt
import os

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)

mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/studytrack")
client = MongoClient(mongo_uri)
db = client["studytrack"]

users = db["users"]
topics = db["topics"]
study_sessions = db["study_sessions"]


# --- Auth decorator (replaces the broken login_required function) ---

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated


# --- Routes ---

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        # Input validation
        if not name or not email or not password:
            flash("All fields are required.", "error")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "error")
            return render_template("register.html")

        if users.find_one({"email": email}):
            flash("Email already registered. Please log in.", "error")
            return redirect(url_for("login"))

        hashed_password = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt())
        users.insert_one({
            "name": name,
            "email": email,
            "password": hashed_password,
            "created_at": datetime.utcnow()
        })

        flash("Account created. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""

        if not email or not password:
            flash("Email and password are required.", "error")
            return render_template("login.html")

        user = users.find_one({"email": email})
        if user and bcrypt.checkpw(password.encode("utf-8"), user["password"]):
            session.permanent = True
            session["user_id"] = str(user["_id"])
            session["name"] = user["name"]
            return redirect(url_for("dashboard"))

        flash("Invalid email or password.", "error")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    user_id = session["user_id"]
    user_topics = list(topics.find({"user_id": user_id}))
    recent_sessions = list(study_sessions.find({"user_id": user_id}).sort("date", -1).limit(5))

    total_minutes = sum(
        s.get("duration", 0)
        for s in study_sessions.find({"user_id": user_id})
    )
    completed_sessions = study_sessions.count_documents({"user_id": user_id})
    topic_count = topics.count_documents({"user_id": user_id})

    completion_percentage = 0
    if topic_count > 0:
        completed_topics = topics.count_documents({"user_id": user_id, "status": "Completed"})
        completion_percentage = round((completed_topics / topic_count) * 100)

    streak = calculate_streak(user_id)

    return render_template(
        "dashboard.html",
        topics=user_topics,
        recent_sessions=recent_sessions,
        total_minutes=total_minutes,
        completed_sessions=completed_sessions,
        completion_percentage=completion_percentage,
        streak=streak
    )


@app.route("/add-topic", methods=["POST"])
@login_required
def add_topic():
    title = (request.form.get("title") or "").strip()
    goal_hours_raw = request.form.get("goal_hours") or ""

    if not title:
        flash("Topic name is required.", "error")
        return redirect(url_for("dashboard"))

    try:
        goal_hours = float(goal_hours_raw)
        if goal_hours <= 0:
            raise ValueError
    except ValueError:
        flash("Goal hours must be a positive number.", "error")
        return redirect(url_for("dashboard"))

    topics.insert_one({
        "user_id": session["user_id"],
        "title": title,
        "goal_hours": goal_hours,
        "completed_minutes": 0,
        "status": "In Progress",
        "created_at": datetime.utcnow()
    })

    flash("Topic added.", "success")
    return redirect(url_for("dashboard"))


@app.route("/add-session", methods=["GET", "POST"])
@login_required
def add_session():
    user_id = session["user_id"]

    if request.method == "POST":
        topic_id_raw = request.form.get("topic_id") or ""
        duration_raw = request.form.get("duration") or ""
        notes = (request.form.get("notes") or "").strip()

        # Validate topic_id
        try:
            topic_oid = ObjectId(topic_id_raw)
        except (InvalidId, Exception):
            flash("Invalid topic selected.", "error")
            return redirect(url_for("add_session"))

        # Validate duration
        try:
            duration = int(duration_raw)
            if duration <= 0:
                raise ValueError
        except ValueError:
            flash("Duration must be a positive whole number.", "error")
            return redirect(url_for("add_session"))

        # Fetch topic — must belong to this user
        topic = topics.find_one({"_id": topic_oid, "user_id": user_id})
        if not topic:
            flash("Topic not found.", "error")
            return redirect(url_for("add_session"))

        study_sessions.insert_one({
            "user_id": user_id,
            "topic_id": topic_id_raw,
            "topic_title": topic["title"],
            "duration": duration,
            "notes": notes,
            "date": datetime.utcnow()
        })

        new_completed = topic.get("completed_minutes", 0) + duration
        goal_minutes = int(topic.get("goal_hours", 0) * 60)
        status = "Completed" if new_completed >= goal_minutes else "In Progress"

        topics.update_one(
            {"_id": topic_oid},
            {"$set": {"completed_minutes": new_completed, "status": status}}
        )

        flash("Session logged.", "success")
        return redirect(url_for("dashboard"))

    user_topics = list(topics.find({"user_id": user_id}))
    return render_template("add_session.html", topics=user_topics)


@app.route("/api/progress")
@login_required
def api_progress():
    user_id = session["user_id"]
    labels = []
    values = []

    for i in range(6, -1, -1):
        day = datetime.utcnow().date() - timedelta(days=i)
        start = datetime.combine(day, datetime.min.time())
        end = datetime.combine(day, datetime.max.time())

        total = sum(
            s.get("duration", 0)
            for s in study_sessions.find({
                "user_id": user_id,
                "date": {"$gte": start, "$lte": end}
            })
        )

        labels.append(day.strftime("%a"))
        values.append(total)

    return jsonify({"labels": labels, "values": values})


def calculate_streak(user_id):
    streak = 0
    today = datetime.utcnow().date()

    for i in range(30):
        day = today - timedelta(days=i)
        start = datetime.combine(day, datetime.min.time())
        end = datetime.combine(day, datetime.max.time())

        count = study_sessions.count_documents({
            "user_id": user_id,
            "date": {"$gte": start, "$lte": end}
        })

        if count > 0:
            streak += 1
        else:
            break

    return streak


if __name__ == "__main__":
    debug_mode = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug_mode)
