from computer_vision.synthetic_format import validate_synthetic_format
import json
from pathlib import Path
from flask import Flask, render_template, request, redirect, url_for, jsonify, send_from_directory, session 
from werkzeug.security import generate_password_hash, check_password_hash
from main import enforce_parking, load_grace_periods, automatic_grace_monitor
import threading
from database import connect_db
from enforcement.violations import update_violations, delete_violation
from datetime import datetime, timedelta
from parking_map_module import get_campus_map_status, toggle_or_update_slot, send_student_expiry_email
import secrets

app = Flask(__name__)
app.secret_key = "wae1234"

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/dashboard")
def dashboard_page():

    if "user_id" not in session:
        return redirect(url_for("index"))

    return redirect("/frontend/dashboard.html")

@app.route("/frontend/<path:filename>")
def serve_frontend(filename):
    return send_from_directory("frontend", filename)

@app.route("/jkdashboard")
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
    return render_template("campus_map.html")

@app.route("/api/campus-map")
def api_campus_map():
    return jsonify(get_campus_map_status())

@app.route("/api/campus-map/toggle/<slot_id>", methods=["POST"])
def api_toggle_slot(slot_id):
    toggle_or_update_slot(slot_id)
    return jsonify({"status": "updated", "slot_id": slot_id})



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

        # Store logged-in user in Flask session
        session.clear()
        session["user_id"] = user[0]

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
        app.logger.exception("Login error.")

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

@app.route("/notifications")
def notifications_page():
    if "user_id" not in session:
        return redirect(url_for("index"))

    return redirect("/frontend/notifications.html")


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


if __name__ == "__main__":

    load_grace_periods()

    monitor_thread = threading.Thread(
        target=automatic_grace_monitor,
        daemon=True
    )

    monitor_thread.start()

    app.run(debug=True, use_reloader=False)




