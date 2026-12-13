# =====================================================================
# MediBook-29 - Notification Service (port 5005)
# Owns the table: notification_log.
#
# Phase 1 endpoints:
#   GET /health
# Phase 2 endpoints:
#   POST /api/notifications/send
#   GET  /api/notifications?patient_id=3
#
# One send (section 5.5):
#   1. calls Appointment for patient_id, doctor_id and slot_id
#   2. calls Patient for the name, email and phone
#   3. calls Doctor twice - the doctor's name and room, then the slot
#   4. for CONFIRMED only, calls Billing for the invoice total
#   5. prints an EMAIL and an SMS, and inserts 2 rows
# =====================================================================
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import (CLINIC_NAME, DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT,
                    DB_USER, HTTP_TIMEOUT, PORT, SERVICE_NAME, SERVICE_URLS)

app = Flask(__name__)

VALID_TYPES = ("CONFIRMED", "CANCELLED", "COMPLETED", "RESCHEDULED")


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


def call_post(url, body):
    try:
        return requests.post(url, json=body, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
        return None


def json_body(response):
    try:
        return response.json()
    except ValueError:
        return None


def text(data, key):
    value = data.get(key)
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def first_name(full_name):
    return str(full_name).split()[0] if str(full_name).strip() else ""


def format_timestamp(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def log_json(row):
    return {
        "notification_id": row["notification_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "channel": row["channel"],
        "type": row["type"],
        "message": row["message"],
        "sent_at": format_timestamp(row["sent_at"]),
    }


def money(value):
    return str(
        Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    )


# ---------------------------------------------------------------------
# Reading the four services (ground rule 1: no table of theirs)
# ---------------------------------------------------------------------
def require(url, what):
    """GET a URL. Returns (body, None) or (None, error_response)."""
    response = call_get(url)
    if response is None:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "%s service is unavailable" % what, 503
        )
    body = json_body(response)
    if response.status_code != 200 or body is None:
        if response.status_code == 404:
            return None, None  # the caller turns this into a 404
        return None, error_response(
            "SERVICE_UNAVAILABLE", "%s service is unavailable" % what, 503
        )
    return body, None


def build_messages(appointment, patient, doctor, slot, invoice):
    """The EMAIL and the SMS for one notification (section 5.5)."""
    kind = appointment["type"].lower()
    number = appointment["appointment_id"]
    when = "%s at %s" % (slot["slot_date"], slot["start_time"])
    where = "room %s" % (doctor.get("room") or "-")
    greeting = "Dear %s" % first_name(patient["name"])

    if appointment["type"] == "CONFIRMED":
        amount = money(invoice["total"]) if invoice else "0.00"
        subject = "[%s] Appointment #%d confirmed" % (CLINIC_NAME, number)
        body = (
            "%s, your appointment with %s is on %s, %s. "
            "Amount due: %s EGP." % (greeting, doctor["name"], when, where, amount)
        )
        sms = "%s: Appt #%d confirmed %s %s. Pay %s EGP." % (
            CLINIC_NAME,
            number,
            slot["slot_date"],
            slot["start_time"],
            amount,
        )
    elif appointment["type"] == "CANCELLED":
        subject = "[%s] Appointment #%d cancelled" % (CLINIC_NAME, number)
        body = "%s, your appointment with %s on %s, %s has been cancelled." % (
            greeting,
            doctor["name"],
            when,
            where,
        )
        sms = "%s: Appt #%d cancelled %s %s." % (
            CLINIC_NAME,
            number,
            slot["slot_date"],
            slot["start_time"],
        )
    else:
        subject = "[%s] Appointment #%d %s" % (CLINIC_NAME, number, kind)
        body = "%s, your appointment with %s on %s, %s is %s." % (
            greeting,
            doctor["name"],
            when,
            where,
            kind.lower(),
        )
        sms = "%s: Appt #%d %s %s %s." % (
            CLINIC_NAME,
            number,
            kind.lower(),
            slot["slot_date"],
            slot["start_time"],
        )

    return subject, body, sms


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


# ---------------------------------------------------------------------
# Send a message - 4 services are called, 2 rows are logged
# ---------------------------------------------------------------------
@app.route("/api/notifications/send", methods=["POST"])
def send():
    data = request.get_json(silent=True) or {}

    appointment_id = data.get("appointment_id")
    if isinstance(appointment_id, bool) or not isinstance(appointment_id, int):
        if isinstance(appointment_id, str) and appointment_id.strip().isdigit():
            appointment_id = int(appointment_id.strip())
        else:
            appointment_id = None
    kind = text(data, "type")

    problems = []
    if appointment_id is None or appointment_id <= 0:
        problems.append("appointment_id must be a positive integer")
    if kind not in VALID_TYPES:
        problems.append(
            "type must be one of %s" % ", ".join(VALID_TYPES)
        )
    if problems:
        return error_response("VALIDATION_ERROR", "; ".join(problems), 400)

    # 1. the appointment itself
    appointment, error = require(
        SERVICE_URLS["appointment"] + "/api/appointments/%d" % appointment_id,
        "Appointment",
    )
    if appointment is None and error is None:
        return error_response(
            "NOT_FOUND", "Appointment %d not found" % appointment_id, 404
        )
    if error is not None:
        return error

    # 2. the patient
    patient, error = require(
        SERVICE_URLS["patient"] + "/api/patients/%d" % appointment["patient_id"],
        "Patient",
    )
    if patient is None and error is None:
        return error_response(
            "NOT_FOUND", "Patient %d not found" % appointment["patient_id"], 404
        )
    if error is not None:
        return error

    # 3. the doctor, then the slot (two calls to the same service)
    doctor, error = require(
        SERVICE_URLS["doctor"] + "/api/doctors/%d" % appointment["doctor_id"],
        "Doctor",
    )
    if doctor is None and error is None:
        return error_response(
            "NOT_FOUND", "Doctor %d not found" % appointment["doctor_id"], 404
        )
    if error is not None:
        return error

    slot, error = require(
        SERVICE_URLS["doctor"] + "/api/slots/%d" % appointment["slot_id"],
        "Doctor",
    )
    if slot is None and error is None:
        return error_response(
            "NOT_FOUND", "Slot %d not found" % appointment["slot_id"], 404
        )
    if error is not None:
        return error

    # 4. only a CONFIRMED message carries the amount
    invoice = None
    if kind == "CONFIRMED":
        invoice, error = require(
            SERVICE_URLS["billing"]
            + "/api/billing/invoices/%d" % appointment_id,
            "Billing",
        )
        if invoice is None and error is None:
            return error_response(
                "NOT_FOUND",
                "Invoice for appointment %d not found" % appointment_id,
                404,
            )
        if error is not None:
            return error

    subject, body, sms = build_messages(
        {"appointment_id": appointment_id, "type": kind},
        patient,
        doctor,
        slot,
        invoice,
    )

    # 5. print both messages, then log both rows
    print("EMAIL TO: %s" % patient.get("email", ""), flush=True)
    print("Subject: %s" % subject, flush=True)
    print("Body: %s" % body, flush=True)
    print("SMS TO: %s | %s" % (patient.get("phone", ""), sms), flush=True)
    print("", flush=True)

    for channel, message in (("EMAIL", body), ("SMS", sms)):
        insert_row(
            "INSERT INTO notification_log "
            "(appointment_id, patient_id, channel, type, message) "
            "VALUES (%s, %s, %s, %s, %s)",
            (appointment_id, appointment["patient_id"], channel, kind, message),
        )

    return jsonify({"logged": 2}), 201


# ---------------------------------------------------------------------
# The messages of one patient
# ---------------------------------------------------------------------
@app.route("/api/notifications", methods=["GET"])
def list_notifications():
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
        "SELECT * FROM notification_log WHERE patient_id = %s "
        "ORDER BY notification_id DESC",
        (int(patient_id),),
    )
    return jsonify([log_json(row) for row in rows])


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
