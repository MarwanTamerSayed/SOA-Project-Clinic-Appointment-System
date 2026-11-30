# =====================================================================
# MediBook-29 - Patient Service (port 5004)
# Owns the table: patients. Passwords are hashed, never returned.
#
# Endpoints:
#   GET  /health
#   POST /api/patients/register
#   POST /api/patients/login
#   GET  /api/patients/<patient_id>
#   GET  /api/patients/<patient_id>/appointments   (calls Appointment)
#   PUT  /api/patients/<patient_id>/visits
# =====================================================================
import re

import mysql.connector
import requests
from flask import Flask, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

from config import (DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER, HTTP_TIMEOUT,
                    PORT, SERVICE_NAME, SERVICE_URLS)

app = Flask(__name__)

PHONE_PATTERN = re.compile(r"^01\d{9}$")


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


def text(data, key):
    value = data.get(key)
    if value is None or isinstance(value, (dict, list)):
        return ""
    return str(value).strip()


def patient_json(row):
    """Never includes password_hash (ground rule 8)."""
    return {
        "patient_id": row["patient_id"],
        "name": row["name"],
        "email": row["email"],
        "phone": row["phone"],
        "insurance_plan_code": row["insurance_plan_code"],
        "completed_visits": row["completed_visits"],
    }


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


# ---------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------
@app.route("/api/patients/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}

    name = text(data, "name")
    email = text(data, "email")
    phone = text(data, "phone")
    password = text(data, "password")
    plan_code = text(data, "insurance_plan_code")

    problems = []
    if not name:
        problems.append("name is required")
    if "@" not in email:
        problems.append("email must contain @")
    if not PHONE_PATTERN.match(phone):
        problems.append("phone must be 11 digits starting with 01")
    if len(password) < 6:
        problems.append("password must be at least 6 characters")
    if problems:
        return error_response("VALIDATION_ERROR", "; ".join(problems), 400)

    # The plan must exist - check it with the Billing Service
    if plan_code:
        response = call_get(
            SERVICE_URLS["billing"] + "/api/billing/plans/" + plan_code
        )
        if response is None:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
            )
        if response.status_code == 404:
            return error_response(
                "VALIDATION_ERROR",
                "Insurance plan %s does not exist" % plan_code,
                400,
            )
        if response.status_code != 200:
            return error_response(
                "SERVICE_UNAVAILABLE", "Billing service is unavailable", 503
            )

    # Email must be unique
    if fetch_one("SELECT patient_id FROM patients WHERE email = %s", (email,)):
        return error_response(
            "EMAIL_EXISTS", "This email is already registered", 409
        )

    patient_id = insert_row(
        "INSERT INTO patients (name, email, phone, password_hash, insurance_plan_code) "
        "VALUES (%s, %s, %s, %s, %s)",
        (name, email, phone, generate_password_hash(password), plan_code or None),
    )

    row = fetch_one("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
    return jsonify(patient_json(row)), 201


# ---------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------
@app.route("/api/patients/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    email = text(data, "email")
    password = text(data, "password")

    if not email or not password:
        return error_response(
            "VALIDATION_ERROR", "email and password are required", 400
        )

    row = fetch_one(
        "SELECT patient_id, name, password_hash FROM patients WHERE email = %s",
        (email,),
    )
    if row is None or not check_password_hash(row["password_hash"], password):
        return error_response(
            "INVALID_CREDENTIALS", "Wrong email or password", 401
        )

    return jsonify({"patient_id": row["patient_id"], "name": row["name"]})


# ---------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------
@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    row = fetch_one("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
    if row is None:
        return error_response("NOT_FOUND", "Patient %d not found" % patient_id, 404)
    return jsonify(patient_json(row))


# ---------------------------------------------------------------------
# Appointments of one patient (the Appointment Service owns them)
# ---------------------------------------------------------------------
@app.route("/api/patients/<int:patient_id>/appointments", methods=["GET"])
def patient_appointments(patient_id):
    if fetch_one("SELECT patient_id FROM patients WHERE patient_id = %s", (patient_id,)) is None:
        return error_response("NOT_FOUND", "Patient %d not found" % patient_id, 404)

    response = call_get(
        SERVICE_URLS["appointment"] + "/api/appointments?patient_id=%d" % patient_id
    )
    if response is None:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503
        )

    try:
        body = response.json()
    except ValueError:
        return error_response(
            "SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503
        )

    if response.status_code != 200:
        error = body.get("error") if isinstance(body, dict) else None
        if not isinstance(error, dict) or "message" not in error:
            return error_response(
                "SERVICE_UNAVAILABLE", "Appointment service is unavailable", 503
            )
    return jsonify(body), response.status_code


# ---------------------------------------------------------------------
# One more completed visit (called by the Appointment Service)
# ---------------------------------------------------------------------
@app.route("/api/patients/<int:patient_id>/visits", methods=["PUT"])
def add_visit(patient_id):
    changed = run_update(
        "UPDATE patients SET completed_visits = completed_visits + 1 "
        "WHERE patient_id = %s",
        (patient_id,),
    )
    if changed == 0:
        return error_response("NOT_FOUND", "Patient %d not found" % patient_id, 404)

    row = fetch_one("SELECT * FROM patients WHERE patient_id = %s", (patient_id,))
    return jsonify(patient_json(row))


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
