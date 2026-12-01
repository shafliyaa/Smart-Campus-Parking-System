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
    cursor.execute("""
        SELECT plate_number, user_role, parking_zone,
            violation_type, violation_time
        FROM parking_violations
        WHERE violation_status = 'Pending'
        AND violation_type = 'Unauthorized parking'
        ORDER BY violation_time DESC
    """)

    clamping_vehicles = cursor.fetchall()

    cursor.execute("""
    SELECT plate_number, user_role, parking_zone, start_time
    FROM grace_periods
    WHERE final_warning_sent = TRUE
    """)

    final_warnings = cursor.fetchall()

    print("Active grace periods:", active_grace_periods)
    print("Total violations:", total_violations)

    cursor.close()
    db.close()

    return render_template(
        "jkdashboard.html",
        active_grace_periods=active_grace_periods,
        total_violations=total_violations,
        final_warnings=final_warnings,
        clamping_vehicles=clamping_vehicles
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

    print("Python time:", datetime.now())
    print("Database time:", records[0]["start_time"] if records else "No records")
    for row in records:

        elapsed = datetime.now() - row["start_time"]
        remaining = timedelta(minutes=10) - elapsed

        total_seconds = max(0, int(remaining.total_seconds()))
        print("Plate:", row["plate_number"])
        print("Start time:", row["start_time"])
        print("Remaining seconds:", total_seconds)

        minutes = total_seconds // 60
        seconds = total_seconds % 60

        row["time_remaining"] = f"{minutes:02d}:{seconds:02d}"
        row["time_remaining_seconds"] = total_seconds

        vehicles.append(row)

    return render_template(
        "grace_periods.html",
        vehicles=vehicles
    )

@app.route("/grace-periods-data")
def grace_periods_data():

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

        total_seconds = max(0, int(remaining.total_seconds()))

        vehicles.append({
            "plate_number": row["plate_number"],
            "user_role": row["user_role"],
            "parking_zone": row["parking_zone"],
            "start_time": row["start_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "time_remaining_seconds": total_seconds
        })

    return {"vehicles": vehicles}

if __name__ == "__main__":

    load_grace_periods()

    monitor_thread = threading.Thread(
        target=automatic_grace_monitor,
        daemon=True
    )

    monitor_thread.start()

    app.run(debug=True, use_reloader=False)


