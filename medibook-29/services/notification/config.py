# =====================================================================
# MediBook-29 - Notification Service - configuration
# Ground rule 6: every URL and every database setting lives in this
# one file. Nothing is hard-coded anywhere else in the code.
# =====================================================================

# --- Team parameters (section 3). Change TEAM_NUMBER only. ----------
TEAM_NUMBER = 29
CLINIC_NAME = "MediBook-" + str(TEAM_NUMBER)
BOOKING_FEE = 20 + TEAM_NUMBER               # EGP, never covered by insurance
LOYALTY_THRESHOLD = 3 + (TEAM_NUMBER % 3)    # completed visits for the discount
LOYALTY_DISCOUNT_PERCENT = 10                # 10 %

# --- This service ---------------------------------------------------
SERVICE_NAME = "notification"
PORT = 5005

# --- Base URL of every service --------------------------------------
SERVICE_URLS = {
    "appointment": "http://localhost:5001",
    "doctor": "http://localhost:5002",
    "billing": "http://localhost:5003",
    "patient": "http://localhost:5004",
    "notification": "http://localhost:5005",
}

# --- MySQL ----------------------------------------------------------
DB_HOST = "localhost"
DB_PORT = 3306
DB_USER = "clinic_user"
DB_PASSWORD = "choose_a_password"
DB_NAME = "clinic_system"

# --- Calls between services (ground rule 5) -------------------------
HTTP_TIMEOUT = 3
