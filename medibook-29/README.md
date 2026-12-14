# MediBook-29 - Clinic Appointment System

Service-Oriented Architecture project (IS434) - **Phase 1 + Phase 2**.

MediBook is a booking and billing system for a private clinic. The system is one
Java JSP web application (the user interface and the API gateway) and five Python
Flask microservices. Every service owns its own tables and they talk to each
other only through REST APIs with JSON.

## Team number

| Parameter | Value | Where it lives |
|---|---|---|
| Team number `T` | **29** | `services/*/config.py` -> `TEAM_NUMBER`, `webapp/src/main/resources/config.properties` -> `team.number` |
| Clinic name | **MediBook-29** | `CLINIC_NAME` / `clinic.name` |
| Booking fee (never covered by insurance) | 20 + 29 = **49.00 EGP** | `BOOKING_FEE` / `booking.fee` |
| Loyalty threshold (completed visits) | 3 + (29 mod 3) = **5** | `LOYALTY_THRESHOLD` |
| Loyalty discount | **10 %** | `LOYALTY_DISCOUNT_PERCENT` |

If the team number ever changes, these are the only places to edit.

## Team members and who owns what

| Member | University ID | Owns |
|---|---|---|
| | | Doctor & Schedule Service (5002) |
| | | Patient Service (5004) |
| | | Billing Service (5003) |
| | | Appointment Service (5001) |
| | | Notification Service (5005) |
| | | JSP web application (8080) |

Every student pushes their own commits to this repository; the commit history
shows who built what.

## Repository structure

```
medibook-29/
  README.md                 this file
  database/
    schema.sql              the whole clinic_system schema
    sample_data.sql         doctors, 20 slots, 3 insurance plans
  services/
    appointment/   app.py  config.py  requirements.txt
    doctor/        app.py  config.py  requirements.txt
    billing/       app.py  config.py  requirements.txt
    patient/       app.py  config.py  requirements.txt
    notification/  app.py  config.py  requirements.txt
  webapp/                   the JSP/Servlet project (Maven WAR)
  postman/
    medibook-29.postman_collection.json
```

## What is built

| Part | Status |
|---|---|
| Database schema + sample data | done |
| Doctor & Schedule Service - all endpoints, safe reserve | done |
| Patient Service - register, login, profile, visits | done |
| Billing Service - plans, **quote, invoices** | done (Phase 1 + 2) |
| `/health` on all 5 services, one error format on all services | done |
| JSP - register, login, index (doctors), slots | done |
| **Billing quote + invoices** (`POST /quote`, `POST/GET /invoices`) | done - Phase 2 |
| **Appointment book + GET** (`POST /book`, `GET /appointments...`) | done - Phase 2 |
| **Notification** (`POST /send`, `GET /notifications`) + console EMAIL/SMS | done - Phase 2 |
| JSP - **book**, **confirmation** pages | done - Phase 2 |
| Postman collection - Phase 1 and Phase 2 requests | done - Phase 2 |
| cancel / complete, compensation, my-appointments, F1, F2 | Phase 3 |

### Endpoints available now

**Doctor & Schedule (http://localhost:5002)**

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | - |
| GET | `/api/doctors?specialty=ENT` | - |
| GET | `/api/doctors/{id}` | 404 |
| GET | `/api/doctors/{id}/slots?date=2026-12-27` | 404 doctor, 400 bad date |
| GET | `/api/slots/{id}` | 404 |
| PUT | `/api/slots/{id}/reserve` | 404, 409 `SLOT_NOT_AVAILABLE` |
| PUT | `/api/slots/{id}/release` | 404, 409 `INVALID_STATUS` |

**Patient (http://localhost:5004)**

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | - |
| POST | `/api/patients/register` | 400, 409 `EMAIL_EXISTS`, 503 |
| POST | `/api/patients/login` | 400, 401 `INVALID_CREDENTIALS` |
| GET | `/api/patients/{id}` | 404 |
| PUT | `/api/patients/{id}/visits` | 404 |
| GET | `/api/patients/{id}/appointments` | 404, 503 (answered from Phase 2 on) |

**Billing (http://localhost:5003)**

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | - |
| GET | `/api/billing/plans/{plan_code}` | 404 |
| POST | `/api/billing/quote` | 400 `VALIDATION_ERROR`, 404 patient/doctor, 503 |
| POST | `/api/billing/invoices` | 400, 404, 409 `INVOICE_EXISTS`, 503 |
| GET | `/api/billing/invoices/{appointment_id}` | 404 |

**Appointment (http://localhost:5001)**

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | - |
| GET | `/api/appointments/{appointment_id}` | 404 |
| GET | `/api/appointments?patient_id=3` | 400 missing/bad `patient_id` |
| POST | `/api/appointments/book` | 400, 404, 409 `SLOT_NOT_AVAILABLE`, 503 |

**Notification (http://localhost:5005)**

| Method | Path | Errors |
|---|---|---|
| GET | `/health` | - |
| POST | `/api/notifications/send` | 400, 404, 503 |
| GET | `/api/notifications?patient_id=3` | 400 missing/bad `patient_id` |

Unknown paths on every service answer with the JSON error format, never an
HTML error page.

---

## Phase 2 - the booking flow

One booking (`POST /api/appointments/book`) runs eight steps:

1. validate `patient_id`, `doctor_id`, `slot_id`, `reason` (400),
2. Patient Service - the patient must exist (404),
3. Doctor Service - the slot must exist and belong to the doctor (404/400),
4. reserve the slot (one `UPDATE`, 409 if somebody was faster),
5. insert the appointment as `CONFIRMED` in the appointments table,
6. Billing Service - create the invoice (201). **If this fails the booking is
   compensated**: the slot is released and the appointment is set to
   `CANCELLED`, then the caller gets `503 SERVICE_UNAVAILABLE`,
7. Notification Service - send the message. If Notification is down the
   booking still succeeds and the answer carries `"notification": "FAILED"`,
8. answer `201` with the booking (doctor, slot, invoice, notification status).

**The price rule** (`build_price` in `services/billing/app.py`, everything is
`Decimal` with `ROUND_HALF_UP`, rounded to 2 decimals):

```
loyalty discount = 10 % of the fee, only after LOYALTY_THRESHOLD visits
insurance       = (fee - discount) x coverage %, capped at max_coverage
total           = fee - discount - insurance + BOOKING_FEE   (49.00, never covered)
```

Worked example for T = 29, GOLD (80 %, cap 600), 0 visits, Dr Mona 600.00:
`600.00 - 0.00 - 480.00 + 49.00 = 169.00 EGP`. With 5 completed visits the
loyalty discount kicks in: `540.00 - 432.00 + 49.00 = 157.00 EGP`.

**Notification** (`POST /api/notifications/send`) calls Appointment, Patient,
Doctor (twice - the doctor then the slot) and, for `CONFIRMED`, Billing for
the invoice total. It prints an `EMAIL` and an `SMS` block on the service
console (with `flush=True`, so redirected output shows them too) and inserts
exactly 2 rows into `notification_log`.

**JSP pages**

| Page | What it does |
|---|---|
| `slots?doctor_id=` | the free slots, each free row has a **Book** link |
| `quote?doctor_id=&slot_id=` | the price breakdown, then the reason form |
| `book` (POST) | calls `POST /api/appointments/book` |
| `confirmation` | appointment number, doctor, room, date, time, total, EMAIL/SMS note |
| `status` | `HealthServlet` - checks all five `/health` endpoints |

---

## Phase 1 submission

* Public GitHub repository with every member's own commits.
* Zip of the repository at this point, named `medibook-29-phase1.zip`.

---

## How to run the system

### 1. Requirements

* Python 3.8+
* MySQL 8.0
* JDK 11 or newer + Maven 3.x (the JSP app uses `java.net.http.HttpClient`)
* Apache Tomcat 10.x (jakarta namespace)

### 2. Database

```bash
mysql -u root -p < database/schema.sql
mysql -u root -p < database/sample_data.sql
```

Create the limited user the services use (same password as in the
`config.py` files):

```sql
CREATE USER 'clinic_user'@'localhost' IDENTIFIED BY 'choose_a_password';
GRANT SELECT, INSERT, UPDATE ON clinic_system.* TO 'clinic_user'@'localhost';
FLUSH PRIVILEGES;
```

If you pick another password, change `DB_PASSWORD` in the five
`services/*/config.py` files.

Patients are **not** inserted with SQL: create them through
`POST http://localhost:5004/api/patients/register` (or the Postman collection)
so their passwords are stored hashed. Create at least 3 test patients: one with
no insurance, one on `BASIC` and one on `GOLD`.

### 3. The five services

Open five terminals, one per service:

```bash
pip install -r services/doctor/requirements.txt     # same list for all five
python services/doctor/app.py                       # 5002
python services/patient/app.py                      # 5004
python services/billing/app.py                      # 5003
python services/appointment/app.py                  # 5001
python services/notification/app.py                 # 5005
```

Check them: `http://localhost:5002/health` returns
`{"service": "doctor", "status": "UP"}` (and so on for every service).

### 4. The JSP web application

```bash
cd webapp
mvn clean package
```

Copy `webapp/target/medibook.war` into Tomcat 10.x `webapps/`, start Tomcat and
open:

```
http://localhost:8080/medibook/
```

(Importing the `webapp` folder as a Maven project in NetBeans, IntelliJ or
Eclipse and running it on Tomcat 10 works too - the IDE must use a JDK 11+.)

Then: register -> log in -> browse the doctors -> filter by specialty -> open
the free slots of a doctor -> press **Book** -> check the price breakdown ->
give a reason -> **Confirm and book** -> the confirmation page with the
appointment number and the amount due. Every page except register and login
redirects to the login page when there is no session, and every 4xx/5xx answer
from a service is shown on `error.jsp` with the service's message instead of a
Java stack trace.

### 5. Postman

Import `postman/medibook-29.postman_collection.json` (68 requests, Phase 1 and
Phase 2, error cases included). Requests inside a folder run top to bottom:
the duplicate reserve, the duplicate email, the duplicate invoice and the
"same slot again" tests depend on the requests above them. Before the
`Book` request, pick a free slot with
`GET {{doctor}}/api/doctors/1/slots` and put its `slot_id` in the body.

---

## Ground rules as implemented

1. **One owner per table.** A service only runs SQL on its own tables; data
   from another service is always fetched through its API (for example
   Patient asks Billing whether an insurance plan exists).
2. **JSON everywhere.** Money is a number rounded to 2 decimals, dates are
   `YYYY-MM-DD`, times are `HH:MM`.
3. **One error format** on every service and on the web app's error page:
   `{"error": {"code": "...", "message": "..."}}`.
4. `GET /health` on every service returns `{"service": "...", "status": "UP"}`.
5. Calls between services use `requests` with `timeout=3` and answer
   `503 SERVICE_UNAVAILABLE` when the other service is down. The web app uses
   `java.net.http.HttpClient` with a 3 second timeout and shows
   *"This service is temporarily unavailable, please try again"*.
6. All URLs and database settings live in one `config.py` per service and in
   one `config.properties` in the JSP app.
7. Parameterized SQL only - `cursor.execute(sql, params)`.
8. Passwords are stored with `werkzeug.security.generate_password_hash` and are
   never returned in any response.

### The safe reserve

Two patients can click "Book" on the same slot at the same moment, so the slot
is reserved in **one** statement and the number of changed rows is checked:

```python
cursor.execute("UPDATE slots SET status='BOOKED' WHERE slot_id=%s AND status='AVAILABLE'",
               (slot_id,))
if cursor.rowcount == 0:
    # slot does not exist (404) or is already booked (409 SLOT_NOT_AVAILABLE)
```
