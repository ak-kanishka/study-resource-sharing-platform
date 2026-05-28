from flask import Flask, render_template, request, redirect, session
from werkzeug.utils import secure_filename
import sqlite3
import os

app = Flask(__name__)
app.secret_key = "study_resource_secret"

app.config["UPLOAD_FOLDER"] = "static/uploads"
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():

    conn = get_db_connection()

    conn.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        password TEXT NOT NULL,
        department TEXT,
        role TEXT DEFAULT 'student'
    )
    """)

    conn.execute("""
    CREATE TABLE IF NOT EXISTS resources (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        title TEXT NOT NULL,
        subject TEXT,
        description TEXT,
        file TEXT,
        link TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()


create_tables()


@app.route("/")
def home():
    return redirect("/login")

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        department = request.form["department"]

        conn = get_db_connection()

        conn.execute(
            "INSERT INTO users (name, email, password, department, role) VALUES (?, ?, ?, ?, ?)",
            (name, email, password, department, "admin")
        )

        conn.commit()
        conn.close()

        return redirect("/login")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()

        conn.close()

        if user:

            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

            return redirect("/dashboard")

        return "Invalid Email or Password"

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect("/login")

    search = request.args.get("search")

    conn = get_db_connection()

    if search:
        resources = conn.execute(
            "SELECT * FROM resources WHERE title LIKE ? OR subject LIKE ? OR description LIKE ?",
            (f"%{search}%", f"%{search}%", f"%{search}%")
        ).fetchall()
    else:
        resources = conn.execute(
            "SELECT * FROM resources"
        ).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        resources=resources
    )

@app.route("/upload_resource", methods=["GET", "POST"])
def upload_resource():

    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":

        title = request.form["title"]
        subject = request.form["subject"]
        description = request.form["description"]
        link = request.form["link"]

        file = request.files["file"]
        file_name = secure_filename(file.filename)

        if file_name:
            file.save(os.path.join(app.config["UPLOAD_FOLDER"], file_name))

        conn = get_db_connection()

        conn.execute(
            "INSERT INTO resources (user_id, title, subject, description, file, link) VALUES (?, ?, ?, ?, ?, ?)",
            (session["user_id"], title, subject, description, file_name, link)
        )

        conn.commit()
        conn.close()

        return redirect("/dashboard")

    return render_template("upload_resource.html")

@app.route("/my_resources")
def my_resources():

    if "user_id" not in session:
        return redirect("/login")

    conn = get_db_connection()

    resources = conn.execute(
        "SELECT * FROM resources WHERE user_id = ?",
        (session["user_id"],)
    ).fetchall()

    conn.close()

    return render_template("my_resources.html", resources=resources)

@app.route("/admin")
def admin():

    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied"

    conn = get_db_connection()

    resources = conn.execute(
        "SELECT * FROM resources"
    ).fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        resources=resources
    )

@app.route("/delete_resource/<int:id>")
def delete_resource(id):

    conn = get_db_connection()

    conn.execute(
        "DELETE FROM resources WHERE id = ?",
        (id,)
    )

    conn.commit()
    conn.close()

    return redirect("/admin")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

if __name__ == "__main__":
    app.run(debug=True)