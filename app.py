import json
import re
import tempfile
import threading
from functools import wraps

from pathlib import Path
from datetime import datetime, timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    jsonify,
    send_from_directory,
    send_file,
    abort,
    session
)

from werkzeug.exceptions import HTTPException
from werkzeug.security import generate_password_hash, check_password_hash

from computer_vision.synthetic_format import validate_synthetic_format
from main import (
    enforce_parking,
    load_grace_periods,
    automatic_grace_monitor,
    DEMO_MODE
)
from database import connect_db
from enforcement.violations import update_violations, delete_violation
from parking_map_module import (
    get_campus_map_status,
    toggle_or_update_slot,
    send_student_expiry_email
)

import secrets

app = Flask(__name__)
app.secret_key = "wae1234"

from flask_cors import CORS
CORS(app, supports_credentials=True)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):

        # Check whether someone is logged in
        if "user_id" not in session:
            return redirect(url_for("jklogin"))

        # Check whether the account is Admin
        if session.get("role") != "Admin":
            return "403 - Access Denied. Admin only.", 403

        return f(*args, **kwargs)

    return decorated_function

@app.route("/index")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard_page():

    if "user_id" not in session:
        return redirect(url_for("index"))

    if session.get("role") == "Admin":
        return redirect(url_for("jkdashboard"))

    return redirect("/frontend/dashboard.html")

@app.route("/frontend/<path:filename>")
def serve_frontend(filename):
    return send_from_directory("frontend", filename)


@app.route("/", methods=["GET", "POST"])
@app.route("/jklogin", methods=["GET", "POST"])
def jklogin():

    # Display JK login page
    if request.method == "GET":
        return render_template("jklogin.html")

    # Process login form
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "jklogin.html",
            error="Please enter your email and password."
        )

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT user_id, password_hash, role
            FROM users
            WHERE email = %s
            LIMIT 1
        """, (email,))

        user = cursor.fetchone()

        if not user or not check_password_hash(user[1], password):
            return render_template(
                "jklogin.html",
                error="Incorrect email or password."
            )

        if user[2] != "Admin":
            return render_template(
                "jklogin.html",
                error="Access denied. Admin account required."
            ), 403

        # Create JK session
        session.clear()
        session["user_id"] = user[0]
        session["role"] = user[2]

        return redirect(url_for("jkdashboard"))

    except Exception:
        app.logger.exception("JK login error")

        return render_template(
            "jklogin.html",
            error="Unable to process login. Please try again."
        ), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


@app.route("/api/jk-login", methods=["POST"])
def api_jk_login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "ERROR",
            "message": "Invalid login data."
        }), 400

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "status": "ERROR",
            "message": "Please enter your email and password."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT
                user_id,
                full_name,
                email,
                password_hash,
                role
            FROM users
            WHERE email = %s
            LIMIT 1
        """, (email,))

        user = cursor.fetchone()

        # Check login credentials
        if not user or not check_password_hash(user[3], password):
            return jsonify({
                "status": "ERROR",
                "message": "Incorrect email or password."
            }), 401

        # Only Admin accounts can access JK website
        if user[4] != "Admin":
            return jsonify({
                "status": "ERROR",
                "message": "Access denied. This login is for JK personnel only."
            }), 403

        # Create Admin session
        session.clear()
        session["user_id"] = user[0]
        session["role"] = user[4]

        return jsonify({
            "status": "SUCCESS",
            "message": "JK login successful!",
            "user": {
                "user_id": user[0],
                "name": user[1],
                "email": user[2],
                "role": user[4]
            }
        }), 200

    except Exception:
        app.logger.exception("JK login error.")

        return jsonify({
            "status": "ERROR",
            "message": "Unable to connect to the database."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

@app.route("/jkdashboard")
@admin_required
def jkdashboard():
    db = connect_db()
    cursor = db.cursor()

    cursor.execute("SELECT COUNT(*) FROM grace_periods")
    active_grace_periods = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM parking_violations")
    total_violations = cursor.fetchone()[0]

    cursor.execute("""
        SELECT violation_id, plate_number, user_role, parking_zone,
        violation_type, violation_time
        FROM parking_violations
        WHERE violation_status = 'Pending'
        AND violation_type LIKE 'Unauthorized parking%'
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



@app.route("/api/jk/violation-alerts", methods=["GET"])
def api_jk_violation_alerts():
    """Return recent pending violations for live JK dashboard warnings."""
    db = connect_db()
    cursor = db.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT
                violation_id,
                plate_number,
                user_role,
                parking_zone,
                violation_type,
                violation_time,
                violation_status
            FROM parking_violations
            WHERE violation_status = 'Pending'
              AND violation_time >= NOW() - INTERVAL 24 HOUR
            ORDER BY violation_time DESC
            LIMIT 50
        """)
        rows = cursor.fetchall()

        alerts = []
        for row in rows:
            event_time = row.get("violation_time")
            alerts.append({
                "violation_id": row["violation_id"],
                "plate_number": row["plate_number"],
                "user_role": row["user_role"],
                "parking_zone": row["parking_zone"],
                "violation_type": row["violation_type"],
                "violation_time": (
                    event_time.isoformat(sep=" ", timespec="seconds")
                    if event_time else None
                ),
                "violation_status": row["violation_status"]
            })

        return jsonify({
            "alerts": alerts,
            "count": len(alerts)
        })
    finally:
        cursor.close()
        db.close()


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
@admin_required
def violations():

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            v.violation_id,
            v.plate_number,
            v.user_role,
            v.parking_zone,
            v.violation_type,
            v.violation_time,
            v.violation_status,
            v.fine_amount,
            v.clamped_at,
            v.released_at,

            COALESCE((
                SELECT SUM(vp.points)
                FROM violation_penalties vp
                WHERE vp.violation_id = v.violation_id
            ), 0) AS demerit_points,

            CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM fine_payments fp
                    WHERE fp.violation_id = v.violation_id
                    AND fp.payment_status = 'Paid'
                )
                THEN 'Paid'
                ELSE 'Unpaid'
            END AS payment_status

        FROM parking_violations v
        ORDER BY v.violation_time DESC
    """)

    records = cursor.fetchall()


    total_violations = len(records)

    pending_count = sum(
        1 for v in records
        if v["violation_status"] == "Pending"
    )

    clamped_count = sum(
        1 for v in records
        if v["violation_status"] == "Clamped"
    )

    released_count = sum(
        1 for v in records
        if v["violation_status"] == "Released"
    )

    cursor.close()
    db.close()

    return render_template(
        "violations.html",
        violations=records,
        total_violations=total_violations,
        pending_count=pending_count,
        clamped_count=clamped_count,
        released_count=released_count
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
@admin_required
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
        grace_minutes = 2 if DEMO_MODE else 10
        remaining = timedelta(minutes=grace_minutes) - elapsed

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
        grace_minutes = 2 if DEMO_MODE else 10
        remaining = timedelta(minutes=grace_minutes) - elapsed

        total_seconds = max(0, int(remaining.total_seconds()))

        vehicles.append({
            "plate_number": row["plate_number"],
            "user_role": row["user_role"],
            "parking_zone": row["parking_zone"],
            "start_time": row["start_time"].strftime("%Y-%m-%d %H:%M:%S"),
            "time_remaining_seconds": total_seconds
        })

    return {"vehicles": vehicles}


@app.route("/mark-clamped/<int:violation_id>", methods=["POST"])
def mark_clamped(violation_id):
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        # 1. Get the violation details
        cursor.execute("""
            SELECT violation_id, user_role, violation_status
            FROM parking_violations
            WHERE violation_id = %s
        """, (violation_id,))

        violation = cursor.fetchone()

        # 2. Check whether the record exists
        if not violation or violation["violation_status"] != "Pending":
            db.rollback()
            return redirect(url_for("clamping_management"))

        # 3. Update the clamping information
        cursor.execute("""
            UPDATE parking_violations
            SET violation_status = 'Clamped',
                fine_amount = 50.00,
                clamped_at = NOW()
            WHERE violation_id = %s
              AND violation_status = 'Pending'
        """, (violation_id,))

        # Prevent duplicate clamping actions
        if cursor.rowcount != 1:
            db.rollback()
            return redirect(url_for("clamping_management"))

        # 4. Give 5 demerit points to Students only
        if violation["user_role"] == "Student":

            cursor.execute("""
                INSERT INTO violation_penalties
                (violation_id, penalty_type, points, penalty_status, issued_at)
                VALUES (%s, 'Demerit Points', 5, 'Issued', NOW())
            """, (violation_id,))

        # 5. Save everything
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

    return redirect(url_for("clamping_management"))

@app.route("/clamping")
@admin_required
def clamping_management():
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    # Pending clamping
    cursor.execute("""
        SELECT *
        FROM parking_violations
        WHERE violation_status = 'Pending'
        AND violation_type LIKE 'Unauthorized parking%'
        ORDER BY violation_time DESC
    """)

    pending_vehicles = cursor.fetchall()

    # Successfully clamped vehicles
    cursor.execute("""
        SELECT
            v.*,

            CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM fine_payments fp
                    WHERE fp.violation_id = v.violation_id
                    AND fp.payment_status = 'Paid'
                )
                THEN 'Paid'
                ELSE 'Unpaid'
            END AS payment_status,

            COALESCE((
                SELECT SUM(vp.points)
                FROM violation_penalties vp
                WHERE vp.violation_id = v.violation_id
            ), 0) AS demerit_points

        FROM parking_violations v
        WHERE v.violation_status = 'Clamped'
        ORDER BY v.violation_time DESC
    """)

    clamped_vehicles = cursor.fetchall()

    cursor.execute("""
        SELECT *
        FROM parking_violations
        WHERE violation_status = 'Released'
        ORDER BY released_at DESC
    """)

    released_vehicles = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "clamping.html",
        pending_vehicles=pending_vehicles,
        clamped_vehicles=clamped_vehicles,
        released_vehicles=released_vehicles
    )


@app.route("/mark-released/<int:violation_id>", methods=["POST"])
def mark_released(violation_id):
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        # 1. Check whether the vehicle is currently clamped
        cursor.execute("""
            SELECT violation_id
            FROM parking_violations
            WHERE violation_id = %s
            AND violation_status = 'Clamped'
        """, (violation_id,))

        vehicle = cursor.fetchone()

        if not vehicle:
            db.rollback()
            return redirect(url_for("clamping_management"))

        # 2. Check whether the fine has been paid
        cursor.execute("""
            SELECT payment_id
            FROM fine_payments
            WHERE violation_id = %s
            AND payment_status = 'Paid'
            LIMIT 1
        """, (violation_id,))

        payment = cursor.fetchone()

        if not payment:
            db.rollback()
            return redirect(url_for("clamping_management"))

        # 3. Update vehicle status to Released
        cursor.execute("""
            UPDATE parking_violations
            SET violation_status = 'Released',
                released_at = NOW()
            WHERE violation_id = %s
            AND violation_status = 'Clamped'
        """, (violation_id,))

        if cursor.rowcount != 1:
            db.rollback()
            return redirect(url_for("clamping_management"))

        # 4. Save changes
        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

    return redirect(url_for("clamping_management"))



@app.route("/occupancy")
@admin_required
def occupancy_dashboard():

    db = None
    cursor = None

    report = None
    history = []
    error_message = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM parking_occupancy
            ORDER BY generated_at DESC, report_id DESC
        """)

        history = cursor.fetchall()

        if history:
            report = history[0]

            report["vehicle_counts"] = {
                "car": report["car_count"],
                "motorcycle": report["motorcycle_count"],
                "bus": report["bus_count"],
                "truck": report["truck_count"]
            }

        else:
            error_message = "No occupancy reports available yet."

    except Exception as error:
        error_message = "Unable to retrieve occupancy data."
        app.logger.error("Occupancy dashboard error: %s", error)

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

    return render_template(
        "occupancy.html",
        report=report,
        history=history,
        error_message=error_message
    )

@app.route("/payment", methods=["GET"])
def payment():

    if "user_id" not in session:
        return redirect(url_for("index"))

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT v.*
            FROM parking_violations v
            JOIN vehicles car
                ON UPPER(car.plate_number) = UPPER(v.plate_number)
            WHERE car.user_id = %s
              AND v.user_role = 'Student'
              AND v.violation_status = 'Clamped'
              AND NOT EXISTS (
                  SELECT 1
                  FROM fine_payments fp
                  WHERE fp.violation_id = v.violation_id
                    AND fp.payment_status = 'Paid'
              )
            ORDER BY v.violation_time DESC
            LIMIT 1
        """, (session["user_id"],))

        violation = cursor.fetchone()

    finally:
        cursor.close()
        db.close()

    return render_template(
        "payment.html",
        violation=violation
    )

@app.route("/api/unpaid-violation", methods=["GET"])
def api_unpaid_violation():

    if "user_id" not in session:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT v.violation_id, v.fine_amount
            FROM parking_violations v
            JOIN vehicles car
                ON UPPER(car.plate_number) = UPPER(v.plate_number)
            WHERE car.user_id = %s
              AND v.user_role = 'Student'
              AND v.violation_status = 'Clamped'
              AND NOT EXISTS (
                  SELECT 1
                  FROM fine_payments fp
                  WHERE fp.violation_id = v.violation_id
                    AND fp.payment_status = 'Paid'
              )
            ORDER BY v.violation_time DESC
            LIMIT 1
        """, (session["user_id"],))

        violation = cursor.fetchone()

        return jsonify({
            "status": "SUCCESS",
            "has_unpaid_violation": violation is not None
        }), 200

    finally:
        cursor.close()
        db.close()


@app.route("/create-payment", methods=["POST"])
def create_payment():

    # Check student login
    if "user_id" not in session:
        return redirect(url_for("index"))

    violation_id = request.form.get("violation_id")
    payment_method = request.form.get("payment_method")

    if payment_method not in ["Online Banking", "Card"]:
        return "Invalid payment method", 400

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        # Check that this fine belongs to the logged-in student
        cursor.execute("""
            SELECT v.violation_id,
                   v.plate_number,
                   v.fine_amount,
                   v.violation_status
            FROM parking_violations v
            JOIN vehicles car
                ON UPPER(car.plate_number) = UPPER(v.plate_number)
            WHERE v.violation_id = %s
              AND car.user_id = %s
              AND v.user_role = 'Student'
            FOR UPDATE
        """, (violation_id, session["user_id"]))

        violation = cursor.fetchone()

        if not violation or violation["violation_status"] != "Clamped":
            db.rollback()
            return "This fine is not eligible for payment.", 400

        # Prevent duplicate payments
        cursor.execute("""
            SELECT payment_id
            FROM fine_payments
            WHERE violation_id = %s
              AND payment_status = 'Paid'
        """, (violation_id,))

        if cursor.fetchone():
            db.rollback()
            return "This fine has already been paid.", 400

        transaction_reference = "SCPS-" + secrets.token_hex(6).upper()

        # Simulate successful payment
        cursor.execute("""
            INSERT INTO fine_payments
            (violation_id, payment_method, payment_amount,
             payment_status, transaction_reference)
            VALUES (%s, %s, %s, 'Paid', %s)
        """, (
            violation_id,
            payment_method,
            violation["fine_amount"],
            transaction_reference
        ))

        db.commit()

        return render_template(
            "payment_success.html",
            plate_number=violation["plate_number"],
            amount=violation["fine_amount"],
            payment_method=payment_method,
            transaction_reference=transaction_reference
        )

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()



@app.route("/api/synthetic-ocr", methods=["POST"])
def receive_synthetic_ocr():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "ERROR",
            "message": "Invalid JSON data."
        }), 400

    required_fields = [
        "demonstration_text",
        "confidence",
        "status",
        "source"
    ]

    for field in required_fields:
        if field not in data:
            return jsonify({
                "status": "ERROR",
                "message": f"Missing field: {field}"
            }), 400

    if data["source"] != "SYNTHETIC":
        return jsonify({
            "status": "ERROR",
            "message": "Only synthetic demonstration data is accepted."
        }), 400

    if data["status"] != "SUCCESS":
        return jsonify({
            "status": "ERROR",
            "message": "Invalid demonstration status."
        }), 400

    # Validate demonstration text
    demonstration_text = data["demonstration_text"]

    if (
        not isinstance(demonstration_text, str)
        or not demonstration_text.strip()
    ):
        return jsonify({
            "status": "ERROR",
            "message": "Demonstration text must be a non-empty string."
        }), 400

    if len(demonstration_text) > 100:
        return jsonify({
            "status": "ERROR",
            "message": "Demonstration text must not exceed 100 characters."
        }), 400

    # Validate synthetic demonstration format
    demonstration_text = demonstration_text.strip().upper()

    format_valid = validate_synthetic_format(demonstration_text)

    if not format_valid:
        return jsonify({
            "status": "ERROR",
            "message": "Invalid synthetic demonstration format.",
            "format_valid": False,
            "format_status": "INVALID"
        }), 400

    format_status = "VALID"

    # Validate confidence
    confidence = data["confidence"]

    if (
        not isinstance(confidence, (int, float))
        or isinstance(confidence, bool)
        or not 0 <= confidence <= 1
    ):
        return jsonify({
            "status": "ERROR",
            "message": "Invalid confidence value."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            INSERT INTO synthetic_ocr_demo (
                demonstration_text,
                confidence,
                status,
                source
            )
            VALUES (%s, %s, %s, %s)
        """, (
            demonstration_text.strip(),
            confidence,
            data["status"],
            data["source"]
        ))

        db.commit()

        demo_id = cursor.lastrowid

        return jsonify({
        "status": "SUCCESS",
        "message": "Synthetic OCR result saved to MySQL.",
        "demo_id": demo_id,
        "received_data": {
            "demonstration_text": demonstration_text,
            "confidence": confidence,
            "status": data["status"],
            "source": data["source"]
        },
        "format_valid": format_valid,
        "format_status": format_status
    }), 200

    except Exception:
        if db is not None:
            db.rollback()

        app.logger.exception("Synthetic OCR database error.")

        return jsonify({
            "status": "ERROR",
            "message": "Unable to save OCR demonstration result."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()



@app.route("/api/synthetic-ocr", methods=["GET"])
def get_synthetic_ocr_records():

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                demo_id,
                demonstration_text,
                confidence,
                status,
                source,
                created_at
            FROM synthetic_ocr_demo
            ORDER BY demo_id DESC
        """)

        records = cursor.fetchall()

        # Convert database values into JSON-compatible values
        for record in records:
            if record["confidence"] is not None:
                record["confidence"] = float(record["confidence"])

            if record["created_at"] is not None:
                record["created_at"] = record["created_at"].isoformat()

        return jsonify({
            "status": "SUCCESS",
            "total_records": len(records),
            "records": records
        }), 200

    except Exception:
        app.logger.exception(
            "Unable to retrieve synthetic OCR records."
        )

        return jsonify({
            "status": "ERROR",
            "message": "Unable to retrieve OCR demonstration records."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

@app.route("/campus-map")
def campus_map_page():
    mode = request.args.get("mode", "").strip()
    if mode in ("Student", "Staff"):
        user_role = mode
    else:
        user_role = "All"  # Untuk JK / admin yang buka dari jkdashboard
    return render_template("campus_map.html", user_role=user_role)

@app.route("/api/campus-map")
def api_campus_map():
    return jsonify(get_campus_map_status())

@app.route("/api/campus-map/toggle/<slot_id>", methods=["POST"])
def api_toggle_slot(slot_id):
    toggle_or_update_slot(slot_id)
    return jsonify({"status": "updated", "slot_id": slot_id})

@app.route("/api/violation-status")
def api_violation_status():
    plate = request.args.get("plate", "").strip().upper()
    if not plate:
        return jsonify({
            "has_unpaid_violation": False,
            "unpaid_count": 0
        })

    db = connect_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT COUNT(*) AS unpaid_count,
               COALESCE(SUM(fine_amount), 0) AS total_fine
        FROM parking_violations
        WHERE UPPER(plate_number) = %s
          AND violation_status IN ('Pending', 'Clamped')
    """, (plate,))
    row = cursor.fetchone()
    cursor.close()
    db.close()

    unpaid_count = int(row["unpaid_count"] or 0)
    return jsonify({
        "has_unpaid_violation": unpaid_count > 0,
        "unpaid_count": unpaid_count,
        "total_fine": float(row["total_fine"] or 0)
    })

@app.route("/api/register", methods=["POST"])
def api_register():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "ERROR",
            "message": "Invalid registration data."
        }), 400

    fullname = str(data.get("fullname", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    role = str(data.get("role", "")).strip()
    matric = str(data.get("matricNumber", "")).strip()
    faculty = str(data.get("faculty", "")).strip()

    # Validate required fields
    if not all([fullname, email, password, role, faculty]):
        return jsonify({
            "status": "ERROR",
            "message": "Please complete all required fields."
        }), 400

    if role not in ["Student", "Staff"]:
        return jsonify({
            "status": "ERROR",
            "message": "Invalid user role."
        }), 400

    if role == "Student" and not matric:
        return jsonify({
            "status": "ERROR",
            "message": "Matriculation number is required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "status": "ERROR",
            "message": "Password must contain at least 8 characters."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        # Check duplicate email
        cursor.execute(
            "SELECT user_id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            return jsonify({
                "status": "ERROR",
                "message": "This email is already registered."
            }), 409

        # Encrypt password
        password_hash = generate_password_hash(password)

        # Save user account only
        cursor.execute("""
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role,
                matric_number,
                faculty
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            fullname,
            email,
            password_hash,
            role,
            matric if role == "Student" else None,
            faculty
        ))

        db.commit()

        return jsonify({
            "status": "SUCCESS",
            "message": "Registration successful! You can now log in."
        }), 201

    except Exception:
        if db is not None:
            db.rollback()

        app.logger.exception("Registration error.")

        return jsonify({
            "status": "ERROR",
            "message": "Registration failed. Please try again."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()

@app.route("/api/login", methods=["POST"])
def api_login():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "status": "ERROR",
            "message": "Invalid login data."
        }), 400

    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not email or not password:
        return jsonify({
            "status": "ERROR",
            "message": "Please enter your email and password."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            SELECT
                u.user_id,
                u.full_name,
                u.email,
                u.password_hash,
                u.role,
                u.matric_number,
                u.faculty,
                v.plate_number
            FROM users u
            LEFT JOIN vehicles v ON u.user_id = v.user_id
            WHERE u.email = %s
            LIMIT 1
        """, (email,))

        user = cursor.fetchone()

        print("LOGIN EMAIL FOUND:", user is not None)

        if user:
            print("PASSWORD MATCH:", check_password_hash(user[3], password))

        if not user or not check_password_hash(user[3], password):
            return jsonify({
                "status": "ERROR",
                "message": "Incorrect email or password. Please try again."
            }), 401

        # Admin accounts must use the separate JK login
        if user[4] == "Admin":
            return jsonify({
                "status": "ERROR",
                "message": "Please use the JK website login."
            }), 403

        # Create normal Student/Staff session
        session.clear()
        session["user_id"] = user[0]
        session["role"] = user[4]

        return jsonify({
            "status": "SUCCESS",
            "message": "Login successful!",
            "user": {
                "user_id": user[0],
                "name": user[1],
                "email": user[2],
                "role": user[4],
                "matricNumber": user[5],
                "faculty": user[6],
                "plate": user[7]
            }
        }), 200

    except Exception:
        app.logger.exception("Normal login error.")

        return jsonify({
            "status": "ERROR",
            "message": "Unable to connect to the database."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


@app.route("/api/profile", methods=["GET"])
def api_profile():

    if "user_id" not in session:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                full_name,
                email,
                role,
                matric_number,
                faculty
            FROM users
            WHERE user_id = %s
        """, (session["user_id"],))

        user = cursor.fetchone()

        if not user:
            return jsonify({
                "status": "ERROR",
                "message": "User not found."
            }), 404

        return jsonify({
            "status": "SUCCESS",
            "fullname": user["full_name"],
            "name": user["full_name"],
            "email": user["email"],
            "role": user["role"],
            "matricNumber": user["matric_number"],
            "faculty": user["faculty"]
        }), 200

    except Exception:
        app.logger.exception("Profile API error.")

        return jsonify({
            "status": "ERROR",
            "message": "Unable to load profile."
        }), 500

    finally:
        if cursor is not None:
            cursor.close()

        if db is not None:
            db.close()


@app.route("/api/my-vehicle", methods=["GET"])
def get_my_vehicle():

    if "user_id" not in session:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                plate_number,
                vehicle_type,
                vehicle_brand,
                vehicle_model,
                vehicle_color
            FROM vehicles
            WHERE user_id = %s
            LIMIT 1
        """, (session["user_id"],))

        vehicle = cursor.fetchone()

        if not vehicle:
            return jsonify({
                "status": "ERROR",
                "message": "No registered vehicle found."
            }), 404

        return jsonify({
            "status": "SUCCESS",
            "plate_number": vehicle["plate_number"],
            "vehicle_type": vehicle["vehicle_type"],
            "vehicle_brand": vehicle["vehicle_brand"],
            "vehicle_model": vehicle["vehicle_model"],
            "vehicle_color": vehicle["vehicle_color"]
        }), 200

    except Exception as e:
        print("Get vehicle error:", e)

        return jsonify({
            "status": "ERROR",
            "message": "Unable to retrieve vehicle information."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if db:
            db.close()


@app.route("/api/register-vehicle", methods=["POST"])
def register_vehicle():
    if "user_id" not in session:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    data = request.get_json() or {}

    plate = str(data.get("plate_number", "")).strip().upper()
    vehicle_type = str(data.get("vehicle_type", "")).strip()
    vehicle_brand = str(data.get("vehicle_brand", "")).strip()
    vehicle_model = str(data.get("vehicle_model", "")).strip()
    vehicle_color = str(data.get("vehicle_color", "")).strip()

    if not plate:
        return jsonify({
            "status": "ERROR",
            "message": "Vehicle plate number is required."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        # Check whether this plate is already registered
        cursor.execute("""
            SELECT vehicle_id
            FROM vehicles
            WHERE plate_number = %s
        """, (plate,))

        if cursor.fetchone():
            return jsonify({
                "status": "ERROR",
                "message": "This vehicle plate is already registered."
            }), 409

        # Register vehicle under the logged-in user
        cursor.execute("""
            INSERT INTO vehicles (
                user_id,
                plate_number,
                vehicle_type,
                vehicle_brand,
                vehicle_model,
                vehicle_color
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            session["user_id"],
            plate,
            vehicle_type or None,
            vehicle_brand or None,
            vehicle_model or None,
            vehicle_color or None
        ))

        db.commit()

        return jsonify({
            "status": "SUCCESS",
            "message": "Vehicle registered successfully."
        }), 201

    except Exception as e:
        if db:
            db.rollback()

        print("Vehicle registration error:", e)

        return jsonify({
            "status": "ERROR",
            "message": "Unable to register vehicle."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

@app.route("/api/my-vehicles", methods=["GET"])
def get_my_vehicles():
    user_id = session.get("user_id") or request.args.get("user_id")

    if not user_id:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                vehicle_id,
                plate_number,
                vehicle_type,
                vehicle_brand,
                vehicle_model,
                vehicle_color
            FROM vehicles
            WHERE user_id = %s
            ORDER BY vehicle_id DESC
        """, (user_id,))

        vehicles = cursor.fetchall()

        return jsonify({
            "status": "SUCCESS",
            "vehicles": vehicles
        }), 200

    except Exception as e:
        print("Get vehicles error:", e)
        return jsonify({
            "status": "ERROR",
            "message": "Unable to retrieve vehicles."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()


@app.route("/api/update-vehicle/<int:vehicle_id>", methods=["PUT"])
def update_vehicle(vehicle_id):
    data = request.get_json() or {}
    user_id = session.get("user_id") or data.get("user_id")

    if not user_id:
        return jsonify({
            "status": "ERROR",
            "message": "Please log in first."
        }), 401

    plate = str(data.get("plate_number", "")).strip().upper()
    vehicle_type = str(data.get("vehicle_type", "")).strip()
    vehicle_brand = str(data.get("vehicle_brand", "")).strip()
    vehicle_model = str(data.get("vehicle_model", "")).strip()
    vehicle_color = str(data.get("vehicle_color", "")).strip()

    if not plate:
        return jsonify({
            "status": "ERROR",
            "message": "Vehicle plate number is required."
        }), 400

    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor()

        cursor.execute("""
            UPDATE vehicles
            SET plate_number = %s,
                vehicle_type = %s,
                vehicle_brand = %s,
                vehicle_model = %s,
                vehicle_color = %s
            WHERE vehicle_id = %s AND user_id = %s
        """, (
            plate,
            vehicle_type or None,
            vehicle_brand or None,
            vehicle_model or None,
            vehicle_color or None,
            vehicle_id,
            user_id
        ))

        if cursor.rowcount == 0:
            db.rollback()
            return jsonify({
                "status": "ERROR",
                "message": "Vehicle not found or no changes made."
            }), 404

        db.commit()

        return jsonify({
            "status": "SUCCESS",
            "message": "Vehicle updated successfully!"
        }), 200

    except Exception as e:
        if db:
            db.rollback()
        print("Update vehicle error:", e)
        return jsonify({
            "status": "ERROR",
            "message": "Unable to update vehicle."
        }), 500

    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
@app.route("/notifications")
def notifications_page():
    if "user_id" not in session:
        return redirect(url_for("index"))

    return redirect("/frontend/notifications.html")

@app.route("/api/notifications", methods=["GET"])
def api_notifications():
    if "user_id" not in session:
        return jsonify([]), 401

    db = None
    cursor = None
    notifications = []

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        # 1. Grace Period aktif (amaran 10 minit) untuk kenderaan user yang login
        cursor.execute("""
            SELECT gp.plate_number, gp.parking_zone, gp.start_time
            FROM grace_periods gp
            JOIN vehicles car
                ON UPPER(car.plate_number) = UPPER(gp.plate_number)
            WHERE car.user_id = %s
            ORDER BY gp.start_time DESC
        """, (session["user_id"],))

        for row in cursor.fetchall():
            elapsed = datetime.now() - row["start_time"]
            remaining_sec = max(0, int((timedelta(minutes=10) - elapsed).total_seconds()))
            mins, secs = remaining_sec // 60, remaining_sec % 60

            notifications.append({
                "type": "violation",
                "icon": "⚠️",
                "title": f"10-Minute Grace Period Warning ({row['plate_number']})",
                "message": (
                    f"Unauthorised parking detected at {row['parking_zone']}. "
                    f"Please move your vehicle within {mins:02d}:{secs:02d} to avoid clamping."
                ),
                "status": "Action Required",
                "statusStyle": "warning-status",
                "style": "warning-card",
                "trigger": "Grace Period Monitor",
                "createdAt": row["start_time"].isoformat()
            })

        # 2. Rekod Violations & Payments untuk kenderaan user yang login
        cursor.execute("""
            SELECT
                v.violation_id,
                v.plate_number,
                v.parking_zone,
                v.violation_type,
                v.violation_status,
                v.fine_amount,
                v.violation_time,
                v.released_at,
                EXISTS (
                    SELECT 1
                    FROM fine_payments fp
                    WHERE fp.violation_id = v.violation_id
                      AND fp.payment_status = 'Paid'
                ) AS is_paid
            FROM parking_violations v
            JOIN vehicles car
                ON UPPER(car.plate_number) = UPPER(v.plate_number)
            WHERE car.user_id = %s
            ORDER BY v.violation_time DESC
        """, (session["user_id"],))

        for v in cursor.fetchall():
            is_paid = bool(v["is_paid"])
            fine_amt = float(v["fine_amount"] or 0)
            v_time = v["released_at"] if (v["violation_status"] == "Released" and v["released_at"]) else v["violation_time"]

            if v["violation_status"] == "Released" or is_paid:
                # Sudah dibayar / selesai -> tab Resolved
                notifications.append({
                    "type": "resolved",
                    "icon": "✅",
                    "title": f"Violation Resolved ({v['plate_number']})",
                    "message": f"Your parking violation at {v['parking_zone']} has been resolved.",
                    "status": "Resolved",
                    "statusStyle": "resolved-status",
                    "style": "resolved-card",
                    "trigger": "Payment / Release Confirmed",
                    "createdAt": v_time.isoformat() if v_time else ""
                })
            elif v["violation_status"] == "Clamped":
                # Sudah dikunci & belum bayar -> tab Payments (ada link ke /payment)
                notifications.append({
                    "type": "payment",
                    "icon": "💳",
                    "title": f"Fine Payment Required ({v['plate_number']})",
                    "message": (
                        f"Your vehicle was clamped at {v['parking_zone']}. "
                        f"Outstanding fine: RM {fine_amt:.2f}."
                    ),
                    "status": "Unpaid",
                    "statusStyle": "danger-status",
                    "style": "danger-card",
                    "trigger": "Clamping Enforcement",
                    "createdAt": v_time.isoformat() if v_time else "",
                    "link": "/payment"
                })
            else:
                # Status Pending (lebih 10 minit, belum clamp) -> tab Violations
                notifications.append({
                    "type": "violation",
                    "icon": "🚨",
                    "title": f"Parking Violation Recorded ({v['plate_number']})",
                    "message": f"{v['violation_type']} at {v['parking_zone']}. Status: {v['violation_status']}.",
                    "status": "Pending",
                    "statusStyle": "danger-status",
                    "style": "danger-card",
                    "trigger": "Automated Enforcement",
                    "createdAt": v_time.isoformat() if v_time else ""
                })

        return jsonify(notifications), 200

    except Exception:
        app.logger.exception("Notifications API error.")
        return jsonify([]), 500

    finally:
        if cursor is not None:
            cursor.close()
        if db is not None:
            db.close()

@app.route("/profile")
def profile_page():
    if "user_id" not in session:
        return redirect(url_for("index"))

    return redirect("/frontend/profile.html")

@app.route("/jk-payment", methods=["GET", "POST"])
def jk_payment():

    violation = None

    if request.method == "POST":
        plate_number = request.form.get("plate_number", "").strip().upper()
        print("JK SEARCH PLATE:", plate_number)

        db = connect_db()
        cursor = db.cursor(dictionary=True)

        try:
            cursor.execute("""
                SELECT v.*
                FROM parking_violations v
                WHERE UPPER(v.plate_number) = %s
                  AND v.violation_status = 'Clamped'
                  AND NOT EXISTS (
                      SELECT 1
                      FROM fine_payments fp
                      WHERE fp.violation_id = v.violation_id
                        AND fp.payment_status = 'Paid'
                  )
                ORDER BY v.violation_time DESC
                LIMIT 1
            """, (plate_number,))

            violation = cursor.fetchone()

        finally:
            cursor.close()
            db.close()

    return render_template(
        "jk_payment.html",
        violation=violation
    )


@app.route("/jk-create-payment", methods=["POST"])
def jk_create_payment():

    violation_id = request.form.get("violation_id")
    payment_method = request.form.get("payment_method")

    if payment_method not in ["Online Banking", "Card"]:
        return "Invalid payment method", 400

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT violation_id, plate_number, user_role,
                   fine_amount, violation_status
            FROM parking_violations
            WHERE violation_id = %s
            FOR UPDATE
        """, (violation_id,))

        violation = cursor.fetchone()

        if not violation:
            db.rollback()
            return "Violation not found.", 404

        if violation["violation_status"] != "Clamped":
            db.rollback()
            return "This fine is not eligible for payment.", 400

        cursor.execute("""
            SELECT payment_id
            FROM fine_payments
            WHERE violation_id = %s
              AND payment_status = 'Paid'
        """, (violation_id,))

        if cursor.fetchone():
            db.rollback()
            return "This fine has already been paid.", 400

        transaction_reference = "SCPS-" + secrets.token_hex(6).upper()

        cursor.execute("""
            INSERT INTO fine_payments
            (violation_id, payment_method, payment_amount,
             payment_status, transaction_reference)
            VALUES (%s, %s, %s, 'Paid', %s)
        """, (
            violation_id,
            payment_method,
            violation["fine_amount"],
            transaction_reference
        ))

        db.commit()

        return render_template(
            "payment_success.html",
            plate_number=violation["plate_number"],
            amount=violation["fine_amount"],
            payment_method=payment_method,
            transaction_reference=transaction_reference,
            dashboard_url=url_for("jkdashboard")
        )

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()



# ============================================================
# CCTV RECORDING MANAGEMENT
# Video chunks are stored in TiDB Cloud; a temporary local
# reconstruction is created only when the browser requests playback.
# ============================================================

@app.route("/cctv")
@app.route("/cctv/recordings")
@admin_required
def cctv_dashboard():
    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                recording_id,
                camera_id,
                start_time,
                end_time,
                duration_seconds,
                total_chunks,
                total_size_bytes,
                recording_status,
                created_at
            FROM cctv_recordings
            ORDER BY start_time DESC, recording_id DESC
            LIMIT 100
        """)
        recordings = cursor.fetchall()

        cursor.execute("""
            SELECT
                event_id,
                camera_id,
                plate_number,
                movement_type,
                event_time,
                confidence,
                recording_id
            FROM vehicle_movement_events
            ORDER BY event_time DESC, event_id DESC
            LIMIT 100
        """)
        movements = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM cctv_recordings")
        total_recordings = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COALESCE(SUM(total_size_bytes), 0) AS total_bytes
            FROM cctv_recordings
            WHERE recording_status = 'COMPLETED'
        """)
        total_storage_bytes = cursor.fetchone()["total_bytes"] or 0

        return render_template(
            "cctv.html",
            recordings=recordings,
            movements=movements,
            total_recordings=total_recordings,
            total_storage_bytes=total_storage_bytes,
            active_view="recordings"
        )

    except Exception:
        app.logger.exception("CCTV dashboard retrieval failed.")
        return render_template(
            "cctv.html",
            recordings=[],
            movements=[],
            total_recordings=0,
            total_storage_bytes=0,
            active_view="recordings",
            error_message="Unable to retrieve CCTV records from the database."
        ), 500

    finally:
        if cursor is not None:
            cursor.close()
        if db is not None:
            db.close()


@app.route("/cctv/movements")
def cctv_movements():
    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                event_id,
                camera_id,
                plate_number,
                movement_type,
                event_time,
                confidence,
                recording_id
            FROM vehicle_movement_events
            ORDER BY event_time DESC, event_id DESC
            LIMIT 500
        """)
        movements = cursor.fetchall()

        cursor.execute("""
            SELECT
                recording_id,
                camera_id,
                start_time,
                end_time,
                duration_seconds,
                total_chunks,
                total_size_bytes,
                recording_status,
                created_at
            FROM cctv_recordings
            ORDER BY start_time DESC, recording_id DESC
            LIMIT 100
        """)
        recordings = cursor.fetchall()

        cursor.execute("SELECT COUNT(*) AS total FROM cctv_recordings")
        total_recordings = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COALESCE(SUM(total_size_bytes), 0) AS total_bytes
            FROM cctv_recordings
            WHERE recording_status = 'COMPLETED'
        """)
        total_storage_bytes = cursor.fetchone()["total_bytes"] or 0

        return render_template(
            "cctv.html",
            recordings=recordings,
            movements=movements,
            total_recordings=total_recordings,
            total_storage_bytes=total_storage_bytes,
            active_view="movements"
        )

    except Exception:
        app.logger.exception("CCTV movement retrieval failed.")
        return "Unable to retrieve CCTV movement history.", 500

    finally:
        if cursor is not None:
            cursor.close()
        if db is not None:
            db.close()


@app.route("/cctv/play/<int:recording_id>")
def play_cctv_recording(recording_id):
    """
    Rebuild the requested MP4 from TiDB BLOB chunks into a temporary
    playback cache. The database remains the permanent video store.
    Flask serves the reconstructed file with HTTP range support.
    """
    db = None
    cursor = None

    try:
        db = connect_db()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                recording_id,
                camera_id,
                total_chunks,
                total_size_bytes,
                recording_status
            FROM cctv_recordings
            WHERE recording_id = %s
            LIMIT 1
        """, (recording_id,))
        recording = cursor.fetchone()

        if not recording:
            abort(404, description="CCTV recording not found.")

        if recording["recording_status"] != "COMPLETED":
            abort(409, description="This recording is not ready for playback.")

        cursor.execute("""
            SELECT chunk_index, chunk_data, chunk_size
            FROM cctv_video_chunks
            WHERE recording_id = %s
            ORDER BY chunk_index ASC
        """, (recording_id,))
        chunks = cursor.fetchall()

        expected_chunks = int(recording["total_chunks"] or 0)
        if expected_chunks < 1 or len(chunks) != expected_chunks:
            raise ValueError("The stored video chunk count does not match its metadata.")

        playback_dir = Path(tempfile.gettempdir()) / "scps_cctv_playback"
        playback_dir.mkdir(parents=True, exist_ok=True)
        playback_path = playback_dir / f"recording_{recording_id}.mp4"

        total_written = 0

        with playback_path.open("wb") as video_file:
            for expected_index, chunk in enumerate(chunks):
                chunk_data = chunk["chunk_data"]

                if int(chunk["chunk_index"]) != expected_index:
                    raise ValueError("The video chunks are missing or out of order.")

                if chunk_data is None or len(chunk_data) != int(chunk["chunk_size"]):
                    raise ValueError(f"Video chunk {expected_index} failed its size check.")

                video_file.write(chunk_data)
                total_written += len(chunk_data)

        expected_size = int(recording["total_size_bytes"] or 0)
        if total_written != expected_size:
            playback_path.unlink(missing_ok=True)
            raise ValueError("The reconstructed video size does not match the database metadata.")

        camera_id = re.sub(r"[^A-Za-z0-9_-]", "_", str(recording["camera_id"]))
        return send_file(
            playback_path,
            mimetype="video/mp4",
            as_attachment=False,
            download_name=f"{camera_id}_recording_{recording_id}.mp4",
            conditional=True,
            max_age=0
        )

    except HTTPException:
        raise
    except Exception:
        app.logger.exception("CCTV playback failed for recording %s.", recording_id)
        raise

    finally:
        if cursor is not None:
            cursor.close()
        if db is not None:
            db.close()

@app.route("/api/violations")
def api_violations():
    plate = request.args.get("plate", "").strip().upper()
    if not plate:
        return jsonify({"violations": []})

    db = connect_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT violation_id, plate_number, parking_zone,
               violation_type, violation_status, fine_amount, violation_time
        FROM parking_violations
        WHERE UPPER(plate_number) = %s
          AND violation_status IN ('Pending', 'Clamped')
        ORDER BY violation_time DESC
    """, (plate,))
    rows = cursor.fetchall()
    cursor.close()
    db.close()

    for r in rows:
        r["fine_amount"] = float(r["fine_amount"] or 0)
        if r.get("violation_time"):
            r["violation_time"] = r["violation_time"].isoformat()

    return jsonify({"violations": rows})


@app.route("/api/pay", methods=["POST"])
def api_pay():
    data = request.get_json(silent=True) or {}
    violation_ids = data.get("violation_ids", [])

    if not violation_ids:
        return jsonify({"status": "ERROR", "message": "No violations selected."}), 400

    db = connect_db()
    cursor = db.cursor()
    placeholders = ",".join(["%s"] * len(violation_ids))
    cursor.execute(f"""
        UPDATE parking_violations
        SET violation_status = 'Released',
            released_at = NOW()
        WHERE violation_id IN ({placeholders})
    """, tuple(violation_ids))
    db.commit()
    cursor.close()
    db.close()

    return jsonify({"status": "SUCCESS"})


@app.route("/api/payment-history")
def api_payment_history():
    plate = request.args.get("plate", "").strip().upper()
    if not plate:
        return jsonify({"history": []})

    db = connect_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT violation_id, plate_number, parking_zone,
               violation_type, violation_status, fine_amount,
               violation_time, released_at
        FROM parking_violations
        WHERE UPPER(plate_number) = %s
          AND violation_status = 'Released'
        ORDER BY released_at DESC, violation_time DESC
    """, (plate,))
    rows = cursor.fetchall()
    cursor.close()
    db.close()

    for r in rows:
        r["fine_amount"] = float(r["fine_amount"] or 0)
        if r.get("violation_time"):
            r["violation_time"] = r["violation_time"].isoformat()
        if r.get("released_at"):
            r["released_at"] = r["released_at"].isoformat()

    return jsonify({"history": rows})

@app.route("/api/jk/violation-alerts", methods=["GET"])
def jk_violation_alerts():
    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                violation_id,
                plate_number,
                user_role,
                parking_zone,
                violation_type,
                violation_time
            FROM parking_violations
            WHERE violation_status = 'Pending'
            ORDER BY violation_time DESC
        """)

        alerts = cursor.fetchall()

        # Convert datetime values into JSON-compatible strings
        for alert in alerts:
            if alert["violation_time"]:
                alert["violation_time"] = alert["violation_time"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

        return jsonify({"alerts": alerts})

    except Exception as e:
        print("JK violation alerts error:", e)
        return jsonify({
            "alerts": [],
            "error": "Unable to retrieve violation alerts"
        }), 500

    finally:
        cursor.close()
        db.close()

@app.route("/api/violation-stats")
def violation_stats():
    db = connect_db()
    cursor = db.cursor()

    try:
        cursor.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN violation_status = 'Pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN violation_status = 'Clamped' THEN 1 ELSE 0 END) AS clamped,
                SUM(CASE WHEN violation_status = 'Released' THEN 1 ELSE 0 END) AS released
            FROM parking_violations
        """)

        result = cursor.fetchone()

        return jsonify({
            "total": result[0] or 0,
            "pending": result[1] or 0,
            "clamped": result[2] or 0,
            "released": result[3] or 0
        })

    finally:
        cursor.close()
        db.close()

@app.route("/api/violations-data")
@admin_required
def get_violations_data():

    db = connect_db()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute("""
            SELECT
                v.violation_id,
                v.plate_number,
                v.user_role,
                v.parking_zone,
                v.violation_type,
                v.violation_time,
                v.violation_status,
                v.fine_amount,
                v.clamped_at,
                v.released_at,

                COALESCE((
                    SELECT SUM(vp.points)
                    FROM violation_penalties vp
                    WHERE vp.violation_id = v.violation_id
                ), 0) AS demerit_points,

                CASE
                    WHEN EXISTS (
                        SELECT 1
                        FROM fine_payments fp
                        WHERE fp.violation_id = v.violation_id
                        AND fp.payment_status = 'Paid'
                    )
                    THEN 'Paid'
                    ELSE 'Unpaid'
                END AS payment_status

            FROM parking_violations v
            ORDER BY v.violation_time DESC
        """)

        records = cursor.fetchall()

        return jsonify({
            "violations": records,
            "total": len(records),
            "pending": sum(
                1 for v in records
                if v["violation_status"] == "Pending"
            ),
            "clamped": sum(
                1 for v in records
                if v["violation_status"] == "Clamped"
            ),
            "released": sum(
                1 for v in records
                if v["violation_status"] == "Released"
            )
        })

    finally:
        cursor.close()
        db.close()
        
@app.route("/jk-logout", methods=["POST"])
@admin_required
def jk_logout():
    session.clear()
    return redirect(url_for("jklogin"))

if __name__ == "__main__":

    load_grace_periods()

    monitor_thread = threading.Thread(
        target=automatic_grace_monitor,
        daemon=True
    )

    monitor_thread.start()

    app.run(debug=True, use_reloader=False)
