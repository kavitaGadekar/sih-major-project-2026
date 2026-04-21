from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import re
from model import predict_scholarship

app = Flask(__name__)
app.secret_key = "dbt_secret_key"

def get_db():
    return sqlite3.connect("dbt.db")

@app.route('/')
def home():
    return render_template('home.html')

# ================= REGISTER =================
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':

        name = request.form['name'].strip()
        email = request.form['email'].strip()
        aadhaar = request.form['aadhaar'].strip()
        bank_name = request.form['bank_name'].strip()
        account_no = request.form['account_no'].strip()
        mobile = request.form['mobile'].strip()
        password = request.form['password'].strip()
        hashed_password = generate_password_hash(password)

        # ================= VALIDATIONS =================

        # ✅ Full Name Validation (First + Middle + Last)
        if not re.match(r"^[A-Za-z]+( [A-Za-z]+){2,}$", name):
            return render_template(
                "register.html",
                error="Please enter your Full Name (First + Middle + Last Name). Example: Kajal Baburao Gdekar"
            )

        # ✅ Email Validation
        if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
            return render_template(
                "register.html",
                error="Please enter a valid Email address"
            )

        # ✅ Aadhaar Validation
        if not aadhaar.isdigit() or len(aadhaar) != 12:
            return render_template(
                "register.html",
                error="Aadhaar must be exactly 12 digits"
            )

        # ✅ Mobile Validation
        if not mobile.isdigit() or len(mobile) != 10:
            return render_template(
                "register.html",
                error="Mobile number must be exactly 10 digits"
            )

        # ✅ Account Number Validation
        if not account_no.isdigit() or not (10 <= len(account_no) <= 16):
            return render_template(
                "register.html",
                error="Account number must be 10 to 16 digits"
            )

        # ✅ Strong Password Validation
        if not re.match(r"^(?=.*[A-Z])(?=.*\d).{6,}$", password):
            return render_template(
                "register.html",
                error="Password must be minimum 6 characters, include 1 uppercase letter and 1 number"
            )

        dbt_status = "Pending"

        conn = get_db()
        cur = conn.cursor()

        # ✅ Check if Email or Aadhaar already exists
        cur.execute("SELECT * FROM students WHERE email=? OR aadhaar=?", (email, aadhaar))
        existing = cur.fetchone()

        if existing:
            conn.close()
            return render_template(
                "register.html",
                error="Email or Aadhaar already registered"
            )
        dbt_status = "Pending"
        # ================= INSERT =================
        cur.execute("""
        INSERT INTO students (name, email, aadhaar, bank_name, account_no, dbt_status, mobile, password)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (name, email, aadhaar, bank_name, account_no, dbt_status, mobile, hashed_password))

        conn.commit()
        conn.close()

        return redirect('/login')

    return render_template('register.html')

# ================= LOGIN =================
# ================= LOGIN =================
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':

        email = request.form['email'].strip()
        password = request.form['password'].strip()

        conn = get_db()
        cur = conn.cursor()

        # Email ने user शोधतो
        cur.execute("SELECT * FROM students WHERE email=?", (email,))
        user = cur.fetchone()

        conn.close()

        if user and check_password_hash(user[7], password):
            session['student_id'] = user[0]
            session['student_name'] = user[1]
            return redirect('/dashboard')
        else:
            return render_template("login.html", error="Invalid Email or Password")

    return render_template("login.html")
# ================= ADMIN LOGIN =================
@app.route('/admin_login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        # Simple hardcoded admin credentials
        if username == "admin" and password == "admin123":
            session['admin'] = True
            return redirect('/admin')
        else:
            return render_template("admin_login.html", error="Invalid Admin Credentials")

    return render_template("admin_login.html")
# ================= ADMIN PANEL =================
@app.route('/admin')
def admin():
    if 'admin' not in session:
        return redirect('/admin_login')

    conn = get_db()
    cur = conn.cursor()

    # student list
    cur.execute("SELECT id, name, dbt_status FROM students")
    students = cur.fetchall()

    # counts
    cur.execute("SELECT COUNT(*) FROM students")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM students WHERE dbt_status='Enabled'")
    enabled = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM students WHERE dbt_status='Pending'")
    pending = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM students WHERE dbt_status='Not Enabled'")
    not_enabled = cur.fetchone()[0]

    conn.close()

    return render_template(
        "admin.html",
        students=students,
        total=total,
        enabled=enabled,
        pending=pending,
        not_enabled=not_enabled
    )
@app.route('/update_status/<int:student_id>/<status>')
def update_status(student_id, status):
    if 'admin' not in session:
        return redirect('/admin_login')

    # space problem fix
    if status == "NotEnabled":
        status = "Not Enabled"

    conn = get_db()
    cur = conn.cursor()

    cur.execute("UPDATE students SET dbt_status=? WHERE id=?", (status, student_id))

    conn.commit()
    conn.close()

    return redirect('/admin')
# ================= DASHBOARD =================
@app.route('/dashboard')
def dashboard():
    if 'student_id' not in session:
        return redirect('/login')

    student_id = session['student_id']
    student_name = session['student_name']   # 👈 नाव घेतोय

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT dbt_status
        FROM students
        WHERE id = ?
    """, (student_id,))

    data = cur.fetchone()
    conn.close()

    dbt_status = data[0] if data else None

    return render_template("dashboard.html",
                           student_name=student_name,
                           dbt_status=dbt_status)

# ================= LOGOUT =================
@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')
@app.route('/predict', methods=['GET','POST'])
def predict():
    if request.method == 'POST':
        income = int(request.form['income'])
        marks = int(request.form['marks'])
        attendance = int(request.form['attendance'])

        result = predict_scholarship(income, marks, attendance)

        return render_template('predict.html', result=result)

    return render_template('predict.html')
# ================= OTHER ROUTES =================
@app.route('/awareness')
def awareness():
    return render_template('awareness.html')

@app.route('/difference')
def difference():
    return render_template('difference.html')

@app.route('/survey', methods=['GET','POST'])
def survey():
    if request.method == 'POST':
        aadhaar = request.form['aadhaar']
        dbt = request.form['dbt']

        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO survey VALUES (NULL,1,?,?)",
                    (aadhaar, dbt))
        conn.commit()
        conn.close()

        return render_template('result.html', aadhaar=aadhaar, dbt=dbt)

    return render_template('survey.html')
@app.route('/chatbot')
def chatbot():
    return render_template("chatbot.html")

if __name__ == '__main__':
    app.run(debug=True)
    