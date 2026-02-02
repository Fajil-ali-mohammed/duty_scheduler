import sqlite3
from flask import Flask, render_template, request, redirect, session, url_for

app = Flask(__name__)
app.secret_key = "duty_scheduler_secret"

DB_NAME = "database.db"

# ---------------- DATABASE SETUP ----------------
def get_db():
    return sqlite3.connect(DB_NAME)

def init_db():
    db = get_db()
    cur = db.cursor()

    # Users table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            password TEXT
        )
    """)

    # Duties table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS duties (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            duty_date TEXT,
            shift TEXT
        )
    """)

    # Swap requests table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS swap_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            from_user INTEGER,
            to_user INTEGER,
            duty_date TEXT,
            status TEXT DEFAULT 'Pending'
        )
    """)

    db.commit()
    db.close()

# ---------------- ROUTES ----------------

@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        name = request.form["name"]
        password = request.form["password"]

        db = get_db()
        cur = db.cursor()
        cur.execute(
            "SELECT id FROM users WHERE name=? AND password=?",
            (name, password)
        )
        user = cur.fetchone()
        db.close()

        if user:
            session["user_id"] = user[0]
            session["username"] = name
            return redirect("/dashboard")
        else:
            return "Invalid login"

    return render_template("login.html")

@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/")

    db = get_db()
    cur = db.cursor()
    cur.execute(
        "SELECT duty_date, shift FROM duties WHERE user_id=?",
        (session["user_id"],)
    )
    duties = cur.fetchall()
    db.close()

    return render_template("dashboard.html", duties=duties)

@app.route("/add_duty", methods=["POST"])
def add_duty():
    if "user_id" not in session:
        return redirect("/")

    duty_date = request.form["date"]
    shift = request.form["shift"]

    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO duties (user_id, duty_date, shift) VALUES (?, ?, ?)",
        (session["user_id"], duty_date, shift)
    )
    db.commit()
    db.close()

    return redirect("/dashboard")
@app.route("/admin")
def admin():
    if "username" not in session or session["username"] != "admin":
        return redirect("/dashboard")

    db = get_db()
    cur = db.cursor()

    cur.execute("SELECT id, name FROM users")
    users = cur.fetchall()

    cur.execute("""
        SELECT users.name, duties.duty_date, duties.shift
        FROM duties
        JOIN users ON duties.user_id = users.id
    """)
    duties = cur.fetchall()

    db.close()

    return render_template("admin.html", users=users, duties=duties)


@app.route("/swap", methods=["POST"])
def swap():
    if "user_id" not in session:
        return redirect("/")

    to_user = request.form["to_user"]
    duty_date = request.form["date"]

    db = get_db()
    cur = db.cursor()
    cur.execute(
        "INSERT INTO swap_requests (from_user, to_user, duty_date) VALUES (?, ?, ?)",
        (session["user_id"], to_user, duty_date)
    )
    db.commit()
    db.close()

    return redirect("/dashboard")

@app.route("/swap_requests")
def swap_requests():
    if "user_id" not in session:
        return redirect("/")

    db = get_db()
    cur = db.cursor()
    cur.execute("""
        SELECT id, duty_date, status
        FROM swap_requests
        WHERE to_user=?
    """, (session["user_id"],))
    requests = cur.fetchall()
    db.close()

    return render_template("swap_requests.html", requests=requests)

@app.route("/approve/<int:req_id>")
def approve(req_id):
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "UPDATE swap_requests SET status='Approved' WHERE id=?",
        (req_id,)
    )
    db.commit()
    db.close()
    return redirect("/swap_requests")

@app.route("/reject/<int:req_id>")
def reject(req_id):
    db = get_db()
    cur = db.cursor()
    cur.execute(
        "UPDATE swap_requests SET status='Rejected' WHERE id=?",
        (req_id,)
    )
    db.commit()
    db.close()
    return redirect("/swap_requests")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# ---------------- MAIN ----------------
if __name__ == "__main__":
    init_db()

    # Create default users (only once)
    db = get_db()
    cur = db.cursor()
    cur.execute("INSERT OR IGNORE INTO users (name, password) VALUES ('admin','1234')")
    cur.execute("INSERT OR IGNORE INTO users (name, password) VALUES ('staff1','1234')")
    db.commit()
    db.close()

    print("Duty Scheduler App Running...")
    app.run(debug=True)
