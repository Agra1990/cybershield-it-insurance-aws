from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

app = Flask(__name__)
app.secret_key = 'super-secret-insurance-key-change-me'

# Replace with your Amazon RDS MySQL endpoint and credentials
DB_CONFIG = {
    'host': 'database-1.cpqswcak4791.ap-southeast-2.rds.amazonaws.com',
    'user': 'admin',
    'password': 'admin1',
    'database': 'it_insurance_db'
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return render_template('login.html')

@app.route('/register', methods=['POST'])
def register():
    company_name = request.form['company_name']
    email = request.form['email']
    password = generate_password_hash(request.form['password'])

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO users (company_name, email, password_hash) VALUES (%s, %s, %s)",
            (company_name, email, password)
        )
        conn.commit()
        msg, success = "Account created! Please sign in.", True
    except mysql.connector.IntegrityError:
        msg, success = "Email already registered.", False
    finally:
        cursor.close()
        conn.close()

    return render_template('login.html', message=msg, success=success)

@app.route('/login', methods=['POST'])
def login():
    email = request.form['email']
    password = request.form['password']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, company_name, password_hash FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if user and check_password_hash(user[2], password):
        session['user_id'] = user[0]
        session['company_name'] = user[1]
        return redirect(url_for('dashboard'))

    return render_template('login.html', message="Invalid email or password.", success=False)

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, policy_type, coverage_amount, status FROM policies WHERE user_id = %s",
        (session['user_id'],)
    )
    policies = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template('dashboard.html', company_name=session['company_name'], policies=policies)

@app.route('/add_policy', methods=['POST'])
def add_policy():
    if 'user_id' not in session:
        return redirect(url_for('index'))

    policy_type = request.form['policy_type']
    coverage_amount = request.form['coverage_amount']

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO policies (user_id, policy_type, coverage_amount) VALUES (%s, %s, %s)",
        (session['user_id'], policy_type, coverage_amount)
    )
    conn.commit()
    cursor.close()
    conn.close()

    return redirect(url_for('dashboard'))

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)

