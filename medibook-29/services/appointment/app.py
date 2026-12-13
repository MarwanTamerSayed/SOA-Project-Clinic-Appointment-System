# =====================================================================
# MediBook-29 - Appointment Service (port 5001)
# Owns the table: appointments. It coordinates the other services.
#
# Phase 1 endpoints:
#   GET /health
# Phase 2 endpoints:
#   GET  /api/appointments/<appointment_id>
#   GET  /api/appointments?patient_id=3
#   POST /api/appointments/book          (steps 1 to 8 of section 6.1)
# Phase 3 adds: PUT  /api/appointments/<id>/cancel,
#               PUT  /api/appointments/<id>/complete,
#               PUT  /api/appointments/<id>/reschedule   (F2)
#
# The booking must never leave a slot BOOKED with no appointment, or an
# appointment with no invoice - that is what step 6 compensates.
# =====================================================================
from datetime import datetime

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import (DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER,
                    HTTP_TIMEOUT, PORT, SERVICE_NAME, SERVICE_URLS)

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


def insert_row(sql, params=()):
    """Run an INSERT and commit. Returns the new auto-increment id."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def call_get(url):
    """Call another service. Returns the response, or None if it is down."""
    try:
        return requests.get(url, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
        return None


def call_put(url):
    try:
        return requests.put(url, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
        return None


def call_post(url, body):
    try:
        return requests.post(url, json=body, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
        return None


def json_body(response):
    """The JSON of a reply, or None if the service answered rubbish."""
    try:
        return response.json()
    except ValueError:
        return None


def positive_int(data, key):
    """A positive integer, or None if it is missing / not a number."""
    value = data.get(key)
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if value > 0 else None
    if isinstance(value, float) and value.is_integer():
        return int(value) if value > 0 else None
    if isinstance(value, str) and value.strip().isdigit():
        number = int(value.strip())
        return number if number > 0 else None
    return None


def text(data, key):
    value = data.get(key)
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def format_timestamp(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def appointment_json(row):
    return {
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "doctor_id": row["doctor_id"],
        "slot_id": row["slot_id"],
        "reason": row["reason"],
        "status": row["status"],
        "created_at": format_timestamp(row["created_at"]),
        "updated_at": format_timestamp(row["updated_at"]),
    }


def compensate(appointment_id, slot_id):
    """Undo a booking so no slot stays BOOKED without an invoice."""
    call_put(SERVICE_URLS["doctor"] + "/api/slots/%d/release" % slot_id)
    run_update(
        "UPDATE appointments SET status = 'CANCELLED' WHERE appointment_id = %s",
        (appointment_id,),
    )


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


# ---------------------------------------------------------------------
# One appointment / the appointments of one patient
# ---------------------------------------------------------------------
@app.route("/api/appointments/<int:appointment_id>", methods=["GET"])
def get_appointment(appointment_id):
    row = fetch_one(
        "SELECT * FROM appointments WHERE appointment_id = %s",
        (appointment_id,),
    )
    if row is None:
        return error_response(
            "NOT_FOUND", "Appointment %d not found" % appointment_id, 404
        )
    return jsonify(appointment_json(row))


@app.route("/api/appointments", methods=["GET"])
def list_appointments():
    patient_id = request.args.get("patient_id")
    if patient_id is None or not str(patient_id).strip():
        return error_response(
            "VALIDATION_ERROR", "patient_id is required", 400
        )
    if not str(patient_id).strip().isdigit():
        return error_response(
            "VALIDATION_ERROR", "patient_id must be a positive integer", 400
        )

    rows = fetch_all(
        "SELECT * FROM appointments WHERE patient_id = %s "
        "ORDER BY appointment_id DESC",
        (int(patient_id),),
    )
    return jsonify([appointment_json(row) for row in rows])


# ---------------------------------------------------------------------
# Book an appointment - section 6.1, steps 1 to 8
# ---------------------------------------------------------------------
@app.route("/api/appointments/book", methods=["POST"])
def book():
    data = request.get_json(silent=True) or {}

    # 1. the body must carry all four fields
    patient_id = positive_int(data, "patient_id")
    doctor_id = positive_int(data, "doctor_id")
    slot_id = positive_int(data, "slot_id")
    reason = text(data, "reason")

    problems = []
    if patient_id is None:
        problems.append("patient_id must be a positive integer")
    if doctor_id is None:
        problems.append("doctor_id must be a positive integer")
    if slot_id is None:
        problems.append("slot_id must be a positive integer")
    if not reason:
        problems.append("reason is required")
    if problems:
        return error_response(
            "VALIDATION_ERROR", "; ".join(problems), 400
        )

    # 2. the patient must exist
    response = call_get(SERVICE_URLS["patient"] + "/api/patients/%d" % patient_id)
    if response is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Patient service is unavailable", 503
        )
    if response.status_code == 404:
        return error_response(
            "NOT_FOUND", "Patient %d not found" % patient_id, 404
        )
    if response.status_code != 200 or json_body(response) is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Patient service is unavailable", 503
        )

    # 3. the slot must exist and belong to the requested doctor
    response = call_get(SERVICE_URLS["doctor"] + "/api/slots/%d" % slot_id)
    if response is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if response.status_code == 404:
        return error_response(
            "NOT_FOUND", "Slot %d not found" % slot_id, 404
        )
    slot = json_body(response)
    if response.status_code != 200 or slot is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if slot.get("doctor_id") != doctor_id:
        return error_response(
            "VALIDATION_ERROR",
            "Slot %d does not belong to doctor %d" % (slot_id, doctor_id),
            400,
        )

    # the doctor, for the booking response
    response = call_get(SERVICE_URLS["doctor"] + "/api/doctors/%d" % doctor_id)
    if response is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if response.status_code == 404:
        return error_response(
            "NOT_FOUND", "Doctor %d not found" % doctor_id, 404
        )
    doctor = json_body(response)
    if response.status_code != 200 or doctor is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )

    # 4. take the slot: one UPDATE, then look at rowcount. Two patients
    #    clicking "Book" at the same moment - only one of them wins.
    response = call_put(SERVICE_URLS["doctor"] + "/api/slots/%d/reserve" % slot_id)
    if response is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if response.status_code == 409:
        return error_response(
            "SLOT_NOT_AVAILABLE",
            "Slot %d is already booked" % slot_id,
            409,
        )
    if response.status_code == 404:
        return error_response(
            "NOT_FOUND", "Slot %d not found" % slot_id, 404
        )
    if response.status_code != 200:
        return error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )

    # 5. save the appointment in our own table
    appointment_id = insert_row(
        "INSERT INTO appointments (patient_id, doctor_id, slot_id, reason, "
        "status) VALUES (%s, %s, %s, %s, 'CONFIRMED')",
        (patient_id, doctor_id, slot_id, reason),
    )

    # 6. the invoice. If it fails, undo steps 4 and 5 (compensation):
    #    the slot goes back and the appointment is cancelled.
    response = call_post(
        SERVICE_URLS["billing"] + "/api/billing/invoices",
        {
            "appointment_id": appointment_id,
            "patient_id": patient_id,
            "doctor_id": doctor_id,
        },
    )
    if response is None or response.status_code != 201:
        compensate(appointment_id, slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
        )
    invoice = json_body(response)
    if invoice is None:
        compensate(appointment_id, slot_id)
        return error_response(
            "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
        )

    # 7. the message to the patient. If Notification is down the booking
    #    still succeeds - we only report it as FAILED.
    response = call_post(
        SERVICE_URLS["notification"] + "/api/notifications/send",
        {"appointment_id": appointment_id, "type": "CONFIRMED"},
    )
    notification = (
        "SENT"
        if response is not None and response.status_code == 201
        else "FAILED"
    )

    # 8. the booking response
    return (
        jsonify(
            {
                "appointment_id": appointment_id,
                "status": "CONFIRMED",
                "doctor": {
                    "doctor_id": doctor.get("doctor_id"),
                    "name": doctor.get("name"),
                    "room": doctor.get("room"),
                },
                "slot": {
                    "slot_id": slot.get("slot_id"),
                    "slot_date": slot.get("slot_date"),
                    "start_time": slot.get("start_time"),
                },
                "invoice": {
                    "total": invoice.get("total"),
                    "insurance_covered": invoice.get("insurance_covered"),
                    "booking_fee": invoice.get("booking_fee"),
                },
                "notification": notification,
            }
        ),
        201,
    )


# ---------------------------------------------------------------------
# Errors are always JSON, never an HTML error page
# ---------------------------------------------------------------------
@app.errorhandler(404)
def page_not_found(_error):
    return error_response("NOT_FOUND", "Path not found", 404)


@app.errorhandler(405)
def method_not_allowed(_error):
    return error_response("METHOD_NOT_ALLOWED", "Method not allowed on this path", 405)


@app.errorhandler(500)
def internal_error(_error):
    return error_response("INTERNAL_ERROR", "Unexpected server error", 500)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
