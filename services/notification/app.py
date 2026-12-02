# =====================================================================
# MediBook-29 - Notification Service (port 5005)
# Owns the table: notification_log.
#
# Phase 1 endpoints:
#   GET /health
# Phase 2 adds:  POST /api/notifications/send, GET /api/notifications...
# =====================================================================
from flask import Flask, jsonify

from config import PORT, SERVICE_NAME

app = Flask(__name__)


def error_response(code, message, status):
    """The one error format used by every service (ground rule 3)."""
    return jsonify({"error": {"code": code, "message": message}}), status


# ---------------------------------------------------------------------
# Health check (ground rule 4)
# ---------------------------------------------------------------------
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"service": SERVICE_NAME, "status": "UP"})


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
