from flask import Flask, render_template, request, redirect, url_for
from main import enforce_parking, load_grace_periods, automatic_grace_monitor
import threading
from database import connect_db
from enforcement.violations import update_violations, delete_violation
from datetime import datetime, timedelta

app = Flask(__name__)

@app.route("/")
def jkdashboard():
    db = connect_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM grace_periods")
    active_grace_periods = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM parking_violations")
    total_violations = cursor.fetchone()[0]

    print("Active grace periods:", active_grace_periods)
    print("Total violations:", total_violations)

    cursor.close()
    db.close()

    return render_template(
        "jkdashboard.html",
        active_grace_periods=active_grace_periods,
        total_violations=total_violations
    )


@app.route("/enforcement", methods=["GET", "POST"])
def enforcement():

    message = None

    if request.method == "POST":

        plate_number = request.form["plate_number"]
        role = request.form["role"]
        zone = request.form["zone"]

        message = enforce_parking(
            plate_number,
            role,
            zone
        )

    return render_template(
        "enforcement.html",
        message=message
    )


@app.route("/violations")
def violations():

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT * FROM parking_violations ORDER BY violation_time DESC")

    records = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "violations.html",
        violations=records
    )

@app.route("/update-violation", methods=["POST"])
def update_violation():

    violation_id = request.form["violation_id"]
    new_status = request.form["new_status"]

    update_violations(violation_id, new_status)

    return redirect(url_for("violations"))

@app.route("/delete-violation", methods=["POST"])
def remove_violation():

    violation_id = request.form["violation_id"]

    delete_violation(violation_id)

    return redirect(url_for("violations"))

@app.route("/grace-periods")
def grace_periods_page():

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT plate_number, user_role, parking_zone, start_time
        FROM grace_periods
    """)

    records = cursor.fetchall()

    cursor.close()
    db.close()

    vehicles = []

    for row in records:

        elapsed = datetime.now() - row["start_time"]
        remaining = timedelta(minutes=10) - elapsed

        seconds = max(0, int(remaining.total_seconds()))

        minutes = seconds // 60
        seconds = seconds % 60

        row["time_remaining"] = f"{minutes:02d}:{seconds:02d}"

        vehicles.append(row)

    return render_template(
        "grace_periods.html",
        vehicles=vehicles
    )

if __name__ == "__main__":

    load_grace_periods()

    monitor_thread = threading.Thread(
        target=automatic_grace_monitor,
        daemon=True
    )

    monitor_thread.start()

    app.run(debug=True, use_reloader=False)


