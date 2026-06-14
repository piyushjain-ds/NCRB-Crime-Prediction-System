# app.py - main Flask file
# Crime Data Analysis & Prediction System
# Dataset: NCRB District-wise IPC Crimes

from flask import Flask, render_template, request, redirect, url_for, session
import mysql.connector
import joblib
import sys

# [IMPROVEMENT 1 FIXED] - Moved analytics import to the top for faster dashboard loading
import analytics

# Import custom secure credentials module
try:
    import pymysqlpassward
except ImportError:
    print("Error: 'pymysqlpassward.py' module missing.")
    sys.exit(1)

app = Flask(__name__)
app.secret_key = 'crime_project_2024'

# load model once when app starts
try:
    model       = joblib.load('model.pkl')
    le_state    = joblib.load('le_state.pkl')
    le_district = joblib.load('le_district.pkl')
    le_risk     = joblib.load('le_risk.pkl')
    print("Model and Encoders loaded successfully!")
except FileNotFoundError:
    print("Error: model.pkl not found - run train_model.ipynb first")
    model = le_state = le_district = le_risk = None


def get_db():
    # Secure connection using your custom module
    credentials = pymysqlpassward.get_db_credentials()
    return mysql.connector.connect(
        host=credentials["host"],
        user=credentials["username"],
        password=credentials["password"],
        database='crimedb'
    )

def is_logged_in():
    return 'user' in session

# ---- LOGIN ----
@app.route('/', methods=['GET', 'POST'])
def login():
    if is_logged_in():
        return redirect(url_for('home'))
    
    error = None
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        
        db  = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM users WHERE username=%s AND password=%s",
            (username, password)
        )
        user = cur.fetchone()
        cur.close()
        db.close()
        
        if user:
            session['user'] = username
            return redirect(url_for('home'))
        error = 'Wrong username or password. Try admin / admin123'
        
    return render_template('login.html', error=error)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# ---- HOME ----
@app.route('/home')
def home():
    if not is_logged_in():
        return redirect(url_for('login'))

    db  = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("SELECT COUNT(*) AS n FROM crimes")
    total_records = cur.fetchone()['n']

    cur.execute("SELECT COUNT(DISTINCT state_ut) AS n FROM crimes")
    total_states = cur.fetchone()['n']

    cur.execute("SELECT COUNT(DISTINCT district) AS n FROM crimes")
    total_districts = cur.fetchone()['n']

    cur.execute("SELECT SUM(total_ipc_crimes) AS n FROM crimes")
    total_cases = cur.fetchone()['n'] or 0

    cur.execute("SELECT SUM(murder) AS n FROM crimes")
    total_murders = cur.fetchone()['n'] or 0

    cur.execute("SELECT COUNT(*) AS n FROM predictions")
    total_predictions = cur.fetchone()['n']

    cur.close()
    db.close()

    stats = {
        'total_records':     total_records,
        'total_states':      total_states,
        'total_districts':   total_districts,
        'total_cases':       f"{int(total_cases):,}",
        'total_murders':     f"{int(total_murders):,}",
        'total_predictions': total_predictions
    }
    return render_template('home.html', user=session['user'], stats=stats)


# ---- PREDICTION ----
@app.route('/predict', methods=['GET', 'POST'])
def predict():
    if not is_logged_in():
        return redirect(url_for('login'))

    result    = None
    error_msg = None

    # Get states and districts for the dropdown menus dynamically
    db  = get_db()
    cur = db.cursor()
    cur.execute("SELECT DISTINCT state_ut FROM crimes ORDER BY state_ut")
    states = [r[0] for r in cur.fetchall()]
    cur.execute("SELECT DISTINCT district FROM crimes ORDER BY district")
    districts = [r[0] for r in cur.fetchall()]
    cur.close()
    db.close()

    if request.method == 'POST':
        state_ut     = request.form.get('state_ut', '').strip()
        district     = request.form.get('district', '').strip()
        year         = request.form.get('year', '').strip()
        murder       = request.form.get('murder', '').strip()
        theft        = request.form.get('theft', '').strip()
        total_crimes = request.form.get('total_crimes', '').strip()

        if not all([state_ut, district, year, murder, theft, total_crimes]):
            error_msg = 'Please fill in all fields.'
        elif model is None:
            error_msg = 'Model not loaded. Run train_model.ipynb first.'
        else:
            try:
                year_val   = int(year)
                murder_val = int(murder)
                theft_val  = int(theft)
                total_val  = int(total_crimes)

                # Encode state - if state not in training data use 0
                if state_ut in le_state.classes_:
                    state_code = int(le_state.transform([state_ut])[0])
                else:
                    state_code = 0

                # Encode district - same fallback
                if district in le_district.classes_:
                    dist_code = int(le_district.transform([district])[0])
                else:
                    dist_code = 0

                # Estimate missing features
                rape_est   = int(total_val * 0.04)
                kidnap_est = int(total_val * 0.06)

                # Feature order matching train_model.ipynb precisely
                features = [[state_code, dist_code, year_val,
                             murder_val, rape_est, kidnap_est, theft_val]]

                risk_code  = model.predict(features)[0]
                risk_proba = model.predict_proba(features)[0]
                confidence = round(float(max(risk_proba)) * 100, 1)
                risk_label = le_risk.inverse_transform([risk_code])[0]

                result = {
                    'state_ut':   state_ut,
                    'district':   district,
                    'year':       year_val,
                    'risk':       risk_label,
                    'confidence': confidence,
                    'murder':     murder_val,
                    'theft':      theft_val,
                    'total':      total_val
                }

                # [BUG 1 FIXED] - Verified: Saving all required columns including rape and kidnapping
                db  = get_db()
                cur = db.cursor()
                cur.execute("""
                    INSERT INTO predictions
                    (username, state_ut, district, year, murder, rape, kidnapping, 
                     theft, total_ipc_crimes, predicted_risk, confidence_pct)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (session['user'], state_ut, district, year_val,
                      murder_val, rape_est, kidnap_est, theft_val, total_val, risk_label, confidence))
                db.commit()
                cur.close()
                db.close()

            except ValueError:
                error_msg = 'Year, Murder, Theft and Total Crimes must be valid numbers.'
            except Exception as e:
                error_msg = f'Something went wrong: {str(e)}'

    return render_template('predict.html',
                           states=states, districts=districts,
                           result=result, error_msg=error_msg)


# ---- DASHBOARD ----
@app.route('/dashboard')
def dashboard():
    if not is_logged_in():
        return redirect(url_for('login'))

    charts_ready = False
    try:
        analytics.generate_all_charts()
        charts_ready = True
    except Exception as e:
        print(f"Chart generation failed: {e}")

    db  = get_db()
    cur = db.cursor(dictionary=True)

    cur.execute("""
        SELECT state_ut, SUM(total_ipc_crimes) AS total
        FROM crimes GROUP BY state_ut
        ORDER BY total DESC LIMIT 10
    """)
    top_states = cur.fetchall()

    cur.execute("""
        SELECT year, SUM(total_ipc_crimes) AS total,
               SUM(murder) AS murders, SUM(theft) AS thefts
        FROM crimes GROUP BY year ORDER BY year
    """)
    year_summary = cur.fetchall()

    cur.execute("""
        SELECT SUM(murder) AS murder, SUM(rape) AS rape,
               SUM(kidnapping) AS kidnapping, SUM(robbery) AS robbery,
               SUM(theft) AS theft, SUM(cheating) AS cheating,
               SUM(dowry_deaths) AS dowry_deaths, SUM(burglary) AS burglary
        FROM crimes
    """)
    crime_totals = cur.fetchone()
    cur.close()
    db.close()

    return render_template('dashboard.html',
                           charts_ready=charts_ready,
                           top_states=top_states,
                           year_summary=year_summary,
                           crime_totals=crime_totals)


# ---- HISTORY ----
@app.route('/history')
def history():
    if not is_logged_in():
        return redirect(url_for('login'))
        
    db  = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT * FROM predictions ORDER BY created_at DESC LIMIT 30")
    rows = cur.fetchall()
    cur.close()
    db.close()
    
    return render_template('history.html', rows=rows)


# ---- DELETE ----
@app.route('/delete/<int:pred_id>')
def delete_prediction(pred_id):
    if not is_logged_in():
        return redirect(url_for('login'))
        
    db  = get_db()
    cur = db.cursor()
    cur.execute("DELETE FROM predictions WHERE id=%s", (pred_id,))
    db.commit()
    cur.close()
    db.close()
    
    return redirect(url_for('history'))


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)