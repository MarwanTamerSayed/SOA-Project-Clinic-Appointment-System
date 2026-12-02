# =====================================================================
# MediBook-29 - Doctor & Schedule Service (port 5002)
# Owns the tables: doctors, slots. It calls no other service.
#
# Endpoints:
#   GET  /health
#   GET  /api/doctors?specialty=ENT
#   GET  /api/doctors/<doctor_id>
#   GET  /api/doctors/<doctor_id>/slots?date=2026-12-27
#   GET  /api/slots/<slot_id>
#   PUT  /api/slots/<slot_id>/reserve
#   PUT  /api/slots/<slot_id>/release
# =====================================================================
from datetime import datetime, timedelta

import mysql.connector
from flask import Flask, jsonify, request

from config import (DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, PORT,
                    SERVICE_NAME)

app = Flask(__name__)


# ---------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------
def error_response(code, message, status):
    """The one error format used by every service (ground rule 3)."""
    return jsonify({"error": {"code": code, "message": message}}), status


def get_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )


def fetch_all(sql, params=()):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchall()
    finally:
        conn.close()


def fetch_one(sql, params=()):
    rows = fetch_all(sql, params)
    return rows[0] if rows else None


def run_update(sql, params=()):
    """Run an INSERT/UPDATE and commit. Returns the number of changed rows."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    finally:
        conn.close()


def format_date(value):
    """DATE column -> 'YYYY-MM-DD'."""
    if isinstance(value, datetime):
        value = value.date()
    return value.strftime("%Y-%m-%d")


def format_time(value):
    """TIME column (timedelta) -> 'HH:MM'."""
    if isinstance(value, timedelta):
        value = datetime.min + value
    return value.strftime("%H:%M")


def doctor_json(row):
    return {
        "doctor_id": row["doctor_id"],
        "name": row["name"],
        "specialty": row["specialty"],
        "consultation_fee": round(float(row["consultation_fee"]), 2),
        "room": row["room"],
    }


def slot_json(row):
    return {
        "slot_id": row["slot_id"],
        "doctor_id": row["doctor_id"],
        "slot_date": format_date(row["slot_date"]),
        "start_time": format_time(row["start_time"]),
        "status": row["status"],
    }


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


# ---------------------------------------------------------------------
# Doctors
# ---------------------------------------------------------------------
@app.route("/api/doctors", methods=["GET"])
def list_doctors():
    specialty = request.args.get("specialty")
    if specialty:
        rows = fetch_all(
            "SELECT * FROM doctors WHERE specialty = %s ORDER BY doctor_id",
            (specialty,),
        )
    else:
        rows = fetch_all("SELECT * FROM doctors ORDER BY doctor_id")
    return jsonify([doctor_json(row) for row in rows])


@app.route("/api/doctors/<int:doctor_id>", methods=["GET"])
def get_doctor(doctor_id):
    row = fetch_one("SELECT * FROM doctors WHERE doctor_id = %s", (doctor_id,))
    if row is None:
        return error_response("NOT_FOUND", "Doctor %d not found" % doctor_id, 404)
    return jsonify(doctor_json(row))


@app.route("/api/doctors/<int:doctor_id>/slots", methods=["GET"])
def list_slots(doctor_id):
    # 404 if the doctor does not exist
    doctor = fetch_one(
        "SELECT doctor_id FROM doctors WHERE doctor_id = %s", (doctor_id,)
    )
    if doctor is None:
        return error_response("NOT_FOUND", "Doctor %d not found" % doctor_id, 404)

    # Available slots only, sorted by date and time
    sql = "SELECT * FROM slots WHERE doctor_id = %s AND status = 'AVAILABLE'"
    params = [doctor_id]

    slot_date = request.args.get("date")
    if slot_date:
        try:
            datetime.strptime(slot_date, "%Y-%m-%d")
        except ValueError:
            return error_response(
                "VALIDATION_ERROR", "date must be formatted YYYY-MM-DD", 400
            )
        sql += " AND slot_date = %s"
        params.append(slot_date)

    sql += " ORDER BY slot_date, start_time"
    rows = fetch_all(sql, tuple(params))
    return jsonify([slot_json(row) for row in rows])


# ---------------------------------------------------------------------
# One slot
# ---------------------------------------------------------------------
@app.route("/api/slots/<int:slot_id>", methods=["GET"])
def get_slot(slot_id):
    row = fetch_one("SELECT * FROM slots WHERE slot_id = %s", (slot_id,))
    if row is None:
        return error_response("NOT_FOUND", "Slot %d not found" % slot_id, 404)
    return jsonify(slot_json(row))


# ---------------------------------------------------------------------
# Reserve / release - the reserve must be safe when two patients click
# "Book" at the same moment: one UPDATE, then look at rowcount.
# ---------------------------------------------------------------------
@app.route("/api/slots/<int:slot_id>/reserve", methods=["PUT"])
def reserve_slot(slot_id):
    changed = run_update(
        "UPDATE slots SET status = 'BOOKED' WHERE slot_id = %s AND status = 'AVAILABLE'",
        (slot_id,),
    )
    if changed == 0:
        # Does the slot exist at all?
        if fetch_one("SELECT slot_id FROM slots WHERE slot_id = %s", (slot_id,)) is None:
            return error_response("NOT_FOUND", "Slot %d not found" % slot_id, 404)
        return error_response(
            "SLOT_NOT_AVAILABLE",
            "Slot %d is already booked" % slot_id,
            409,
        )

    row = fetch_one("SELECT * FROM slots WHERE slot_id = %s", (slot_id,))
    return jsonify(slot_json(row))


@app.route("/api/slots/<int:slot_id>/release", methods=["PUT"])
def release_slot(slot_id):
    changed = run_update(
        "UPDATE slots SET status = 'AVAILABLE' WHERE slot_id = %s AND status = 'BOOKED'",
        (slot_id,),
    )
    if changed == 0:
        if fetch_one("SELECT slot_id FROM slots WHERE slot_id = %s", (slot_id,)) is None:
            return error_response("NOT_FOUND", "Slot %d not found" % slot_id, 404)
        return error_response(
            "INVALID_STATUS",
            "Slot %d is not booked" % slot_id,
            409,
        )

    row = fetch_one("SELECT * FROM slots WHERE slot_id = %s", (slot_id,))
    return jsonify(slot_json(row))


# ---------------------------------------------------------------------
# Errors are always JSON, never an HTML error page
# ---------------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(_error):
    return error_response("NOT_FOUND", "Path not found", 404)


@app.errorhandler(500)
def internal_error(_error):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
