# =====================================================================
# MediBook-29 - Billing Service (port 5003)
# Owns the tables: insurance_plans, invoices.
#
# Phase 1 endpoints:
#   GET /health
#   GET /api/billing/plans/<plan_code>
# Phase 2 endpoints:
#   POST /api/billing/quote
#   POST /api/billing/invoices
#   GET  /api/billing/invoices/<appointment_id>
# Phase 3 adds: PUT /api/billing/invoices/<appointment_id>/cancel
#
# Ground rule 1: Billing reads only insurance_plans and invoices.
# The doctor's fee and the patient's plan / visits come from their own
# services, through their APIs.
# =====================================================================
from datetime import datetime
from decimal import ROUND_HALF_UP, Decimal

import mysql.connector
import requests
from flask import Flask, jsonify, request

from config import (BOOKING_FEE, DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT,
                    DB_USER, HTTP_TIMEOUT, LOYALTY_DISCOUNT_PERCENT,
                    LOYALTY_THRESHOLD, PORT, SERVICE_NAME, SERVICE_URLS)

app = Flask(__name__)

CENT = Decimal("0.01")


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


def fetch_one(sql, params=()):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        return cursor.fetchone()
    finally:
        conn.close()


def run_update(sql, params=()):
    """Run an UPDATE and commit. Returns the number of changed rows."""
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


def call_post(url, body):
    try:
        return requests.post(url, json=body, timeout=HTTP_TIMEOUT)
    except requests.RequestException:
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


def money(value):
    """Decimal -> a JSON number rounded to 2 decimals (ground rule 2)."""
    return float(Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP))


def format_timestamp(value):
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    return str(value)


def plan_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": round(float(row["coverage_percent"]), 2),
        "max_coverage": round(float(row["max_coverage"]), 2),
    }


def invoice_json(row):
    return {
        "invoice_id": row["invoice_id"],
        "appointment_id": row["appointment_id"],
        "patient_id": row["patient_id"],
        "consultation_fee": money(row["consultation_fee"]),
        "loyalty_discount": money(row["loyalty_discount"]),
        "insurance_covered": money(row["insurance_covered"]),
        "booking_fee": money(row["booking_fee"]),
        "total": money(row["total"]),
        "status": row["status"],
        "created_at": format_timestamp(row["created_at"]),
    }


# ---------------------------------------------------------------------
# The price rule (section 5.3 of the assignment)
# ---------------------------------------------------------------------
def build_price(fee, completed_visits, plan_row):
    """fee -> the breakdown the patient pays. Everything is Decimal."""
    fee = Decimal(str(fee))

    # 2. the loyalty discount, 10 % once the patient reached the threshold
    if int(completed_visits) >= LOYALTY_THRESHOLD:
        loyalty = (
            fee * Decimal(str(LOYALTY_DISCOUNT_PERCENT)) / Decimal(100)
        ).quantize(CENT, rounding=ROUND_HALF_UP)
    else:
        loyalty = Decimal("0.00")

    # 3. what is left after the discount
    after_discount = (fee - loyalty).quantize(CENT, rounding=ROUND_HALF_UP)

    # 4. insurance covers a part of it, never more than the cap
    plan_code = None
    covered = Decimal("0.00")
    if plan_row is not None:
        plan_code = plan_row["plan_code"]
        percent = Decimal(str(plan_row["coverage_percent"]))
        cap = Decimal(str(plan_row["max_coverage"])).quantize(
            CENT, rounding=ROUND_HALF_UP
        )
        covered = (
            after_discount * percent / Decimal(100)
        ).quantize(CENT, rounding=ROUND_HALF_UP)
        if covered > cap:
            covered = cap

    # 5. the booking fee is never covered by insurance
    booking_fee = Decimal(str(BOOKING_FEE)).quantize(
        CENT, rounding=ROUND_HALF_UP
    )

    # 6. what the patient actually pays
    total = (after_discount - covered + booking_fee).quantize(
        CENT, rounding=ROUND_HALF_UP
    )

    return {
        "consultation_fee": money(fee),
        "loyalty_discount": money(loyalty),
        "insurance_plan": plan_code,
        "insurance_covered": money(covered),
        "booking_fee": money(booking_fee),
        "total": money(total),
    }


def price_for(patient_id, doctor_id):
    """Asks Doctor for the fee and Patient for the plan and visits
    (ground rule 1: their tables are off limits).

    Returns (price, None) on success, or (None, error_response) on failure.
    """
    # The doctor's consultation fee
    response = call_get(SERVICE_URLS["doctor"] + "/api/doctors/%d" % doctor_id)
    if response is None:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if response.status_code == 404:
        return None, error_response(
            "NOT_FOUND", "Doctor %d not found" % doctor_id, 404
        )
    if response.status_code != 200:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    try:
        fee = response.json().get("consultation_fee")
    except ValueError:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )
    if fee is None:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Doctor service is unavailable", 503
        )

    # The patient's insurance plan and completed visits
    response = call_get(
        SERVICE_URLS["patient"] + "/api/patients/%d" % patient_id
    )
    if response is None:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Patient service is unavailable", 503
        )
    if response.status_code == 404:
        return None, error_response(
            "NOT_FOUND", "Patient %d not found" % patient_id, 404
        )
    if response.status_code != 200:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Patient service is unavailable", 503
        )
    try:
        patient = response.json()
    except ValueError:
        return None, error_response(
            "SERVICE_UNAVAILABLE", "Patient service is unavailable", 503
        )

    # The plan itself lives in our own table
    plan_code = patient.get("insurance_plan_code")
    plan_row = None
    if plan_code:
        plan_row = fetch_one(
            "SELECT * FROM insurance_plans WHERE plan_code = %s", (plan_code,)
        )

    completed_visits = patient.get("completed_visits") or 0
    return build_price(fee, completed_visits, plan_row), None


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


# ---------------------------------------------------------------------
# Insurance plans
# ---------------------------------------------------------------------
@app.route("/api/billing/plans/<plan_code>", methods=["GET"])
def get_plan(plan_code):
    row = fetch_one(
        "SELECT * FROM insurance_plans WHERE plan_code = %s", (plan_code,)
    )
    if row is None:
        return error_response(
            "NOT_FOUND", "Insurance plan %s not found" % plan_code, 404
        )
    return jsonify(plan_json(row))


# ---------------------------------------------------------------------
# Price quote - the price breakdown, nothing is saved
# ---------------------------------------------------------------------
@app.route("/api/billing/quote", methods=["POST"])
def quote():
    data = request.get_json(silent=True) or {}

    patient_id = positive_int(data, "patient_id")
    doctor_id = positive_int(data, "doctor_id")
    if patient_id is None or doctor_id is None:
        return error_response(
            "VALIDATION_ERROR",
            "patient_id and doctor_id are required positive integers",
            400,
        )

    price, error = price_for(patient_id, doctor_id)
    if error is not None:
        return error

    body = {"patient_id": patient_id, "doctor_id": doctor_id}
    body.update(price)
    return jsonify(body)


# ---------------------------------------------------------------------
# Invoices - the same calculation, saved once per appointment
# ---------------------------------------------------------------------
@app.route("/api/billing/invoices", methods=["POST"])
def create_invoice():
    data = request.get_json(silent=True) or {}

    appointment_id = positive_int(data, "appointment_id")
    patient_id = positive_int(data, "patient_id")
    doctor_id = positive_int(data, "doctor_id")
    if appointment_id is None or patient_id is None or doctor_id is None:
        return error_response(
            "VALIDATION_ERROR",
            "appointment_id, patient_id and doctor_id are required "
            "positive integers",
            400,
        )

    if fetch_one(
        "SELECT invoice_id FROM invoices WHERE appointment_id = %s",
        (appointment_id,),
    ):
        return error_response(
            "INVOICE_EXISTS",
            "Appointment %d already has an invoice" % appointment_id,
            409,
        )

    price, error = price_for(patient_id, doctor_id)
    if error is not None:
        return error

    insert_row(
        "INSERT INTO invoices (appointment_id, patient_id, consultation_fee, "
        "loyalty_discount, insurance_covered, booking_fee, total) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s)",
        (
            appointment_id,
            patient_id,
            price["consultation_fee"],
            price["loyalty_discount"],
            price["insurance_covered"],
            price["booking_fee"],
            price["total"],
        ),
    )

    row = fetch_one(
        "SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,)
    )
    return jsonify(invoice_json(row)), 201


@app.route("/api/billing/invoices/<int:appointment_id>", methods=["GET"])
def get_invoice(appointment_id):
    row = fetch_one(
        "SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,)
    )
    if row is None:
        return error_response(
            "NOT_FOUND",
            "Invoice for appointment %d not found" % appointment_id,
            404,
        )
    return jsonify(invoice_json(row))


# ---------------------------------------------------------------------
# Cancel an invoice - step 3 of the cancel flow (section 6.2)
# ---------------------------------------------------------------------
@app.route(
    "/api/billing/invoices/<int:appointment_id>/cancel", methods=["PUT"]
)
def cancel_invoice(appointment_id):
    row = fetch_one(
        "SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,)
    )
    if row is None:
        return error_response(
            "NOT_FOUND",
            "Invoice for appointment %d not found" % appointment_id,
            404,
        )
    if row["status"] != "ISSUED":
        return error_response(
            "INVALID_STATUS",
            "Invoice for appointment %d is %s, only ISSUED invoices can "
            "be cancelled" % (appointment_id, row["status"]),
            409,
        )

    run_update(
        "UPDATE invoices SET status = 'CANCELLED' WHERE appointment_id = %s",
        (appointment_id,),
    )
    row = fetch_one(
        "SELECT * FROM invoices WHERE appointment_id = %s", (appointment_id,)
    )
    return jsonify(invoice_json(row))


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
