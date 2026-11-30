# =====================================================================
# MediBook-29 - Billing Service (port 5003)
# Owns the tables: insurance_plans, invoices.
#
# Phase 1 endpoints:
#   GET /health
#   GET /api/billing/plans/<plan_code>
# Phase 2 adds: POST /api/billing/quote, POST /api/billing/invoices,
#               GET/PUT /api/billing/invoices/<appointment_id>...
# =====================================================================
import mysql.connector
from flask import Flask, jsonify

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


def fetch_one(sql, params=()):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, params)
        row = cursor.fetchone()
        return row
    finally:
        conn.close()


def plan_json(row):
    return {
        "plan_code": row["plan_code"],
        "plan_name": row["plan_name"],
        "coverage_percent": round(float(row["coverage_percent"]), 2),
        "max_coverage": round(float(row["max_coverage"]), 2),
    }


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
