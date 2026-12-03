# ⚡ PowerBill India

**A Smart Electricity Bill Calculator & Payment Platform for India**

PowerBill India is a web-based electricity management platform designed to help Indian electricity consumers estimate their electricity bills, fetch their latest outstanding bills, and make online payments through an integrated payment gateway.

The platform aims to support multiple states, Union Territories, electricity distribution companies (DISCOMs), and consumer tariff categories across India.

---

## 1. Project Overview

PowerBill India provides two primary services:

1. **Electricity Bill Calculator** – Estimate electricity bills using meter readings, consumer categories, applicable tariffs, and additional charges.
2. **Fetch & Pay Electricity Bill** – Retrieve the latest outstanding bill through an authorised BBPS integration and pay online.

### Key Objectives

- Simplify electricity bill calculations.
- Support multiple Indian states and electricity providers.
- Provide tariff-based bill estimation.
- Enable secure online electricity bill payments.
- Display current bill details and payment receipts.
- Build a scalable platform for nationwide expansion.

---

## 2. Core Features

### Electricity Bill Calculator

- Previous and current meter readings.
- Automatic electricity consumption calculation.
- State and DISCOM selection.
- Consumer category selection.
- LT, HT and EHT supply types.
- Single-phase and three-phase connections.
- Monthly and bi-monthly billing cycles.
- Progressive tariff slab calculations.
- Fixed and demand charges.
- Electricity duty and fuel adjustment.
- Time-of-Day (ToD) tariff support.
- Configurable custom charges.
- Detailed bill breakdown.

### Fetch & Pay Electricity Bill

- Consumer number entry.
- Current bill retrieval through an authorised BBPS provider.
- Outstanding amount display.
- Razorpay payment gateway integration.
- Payment verification.
- Payment status tracking.
- Digital payment receipt.

**Note:** Actual bill fetching and electricity bill settlement require an authorised BBPS integration and provider-specific credentials. Razorpay handles the payment gateway transaction; it does not independently retrieve electricity bills.

### Administration

- State and DISCOM management.
- Consumer category management.
- Tariff configuration.
- Tariff approval and verification.
- Payment monitoring.
- Integration status monitoring.
- Audit logs.

---

## 3. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database migrations | Alembic |
| Validation | Pydantic |
| Authentication | JWT |
| Password hashing | Argon2 |
| Payment gateway | Razorpay |
| Bill integration | BBPS provider API |
| API documentation | Swagger / OpenAPI |
| Testing | Pytest |

---

## 4. Project Structure

```text
PowerBill-India/
│
├── frontend/
│   ├── index.html
│   ├── calculator.html
│   ├── fetch-pay.html
│   ├── admin.html
│   │
│   ├── css/
│   │   ├── style.css
│   │   ├── responsive.css
│   │   └── animations.css
│   │
│   └── js/
│       ├── app.js
│       ├── calculator.js
│       └── fetch-pay.js
│
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── schema.sql
│   ├── seed_data.sql
│   ├── requirements.txt
│   ├── .env.example
│   │
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── states.py
│   │   ├── discoms.py
│   │   ├── tariffs.py
│   │   ├── calculator.py
│   │   ├── bills.py
│   │   └── payments.py
│   │
│   └── services/
│       ├── __init__.py
│       ├── tariff_engine.py
│       ├── bbps_service.py
│       └── razorpay_service.py
│
├── .gitignore
└── README.md
```

Additional modules, including authentication, tests, and payment reconciliation, will be added as development progresses.

---

## 5. Installation & Setup

### Prerequisites

Install the following:

- Python 3.11 or newer
- PostgreSQL
- Git
- Visual Studio Code
- A modern web browser

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd PowerBill-India
```

Replace the placeholder with your actual repository URL.

### Step 2: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r backend/requirements.txt
```

### Step 4: Configure Environment Variables

Copy the example environment file:

```powershell
Copy-Item backend/.env.example backend/.env
```

Update `backend/.env` with your PostgreSQL credentials and generated JWT secret.

Generate a JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Step 5: Create PostgreSQL Database

Open PostgreSQL and execute:

```sql
CREATE DATABASE powerbill_india;
```

### Step 6: Create Database Tables

From the project root:

```bash
psql -U postgres -d powerbill_india -f backend/schema.sql
```

### Step 7: Insert Initial Seed Data

```bash
psql -U postgres -d powerbill_india -f backend/seed_data.sql
```

The current seed script includes all 28 states, 8 Union Territories, consumer categories, and four initial Odisha DISCOM entries.

Tariff rates are intentionally not seeded until verified against official tariff orders.

### Step 8: Start the Backend

```powershell
cd backend
uvicorn main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

Swagger API documentation:

```text
http://127.0.0.1:8000/docs
```

### Step 9: Start the Frontend

Open a second terminal from the project root:

```bash
python -m http.server 5500 --directory frontend
```

Open:

```text
http://localhost:5500
```

---

## 6. API Endpoints

### States

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/states/` | List states and UTs |
| GET | `/api/states/{state_code}` | Get state details |
| GET | `/api/states/type/states` | List states |
| GET | `/api/states/type/union-territories` | List UTs |

### DISCOMs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/discoms/` | List DISCOMs |
| GET | `/api/discoms/state/{state_code}` | DISCOMs by state |
| GET | `/api/discoms/{discom_code}` | DISCOM details |

### Tariffs

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/tariffs/` | List approved tariffs |
| GET | `/api/tariffs/state/{state_code}` | Tariffs by state |
| GET | `/api/tariffs/discom/{discom_code}` | Tariffs by DISCOM |
| GET | `/api/tariffs/id/{tariff_id}` | Tariff details |

### Calculator

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/calculator/calculate` | Calculate estimated bill |
| GET | `/api/calculator/status` | Calculator status |

### Bills

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/bills/fetch` | Fetch current electricity bill |
| GET | `/api/bills/status` | Check bill integration status |

### Payments

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/payments/create-order` | Create Razorpay order |
| POST | `/api/payments/verify` | Verify payment |
| POST | `/api/payments/webhook` | Process Razorpay webhook |
| GET | `/api/payments/{payment_id}/status` | Check payment status |
| GET | `/api/payments/{payment_id}/receipt` | Retrieve payment receipt |

---

## 7. Electricity Tariff Management

Electricity tariffs vary by:

- State and DISCOM.
- Consumer category.
- Supply type.
- Sanctioned load and contract demand.
- Meter type and billing cycle.
- Time-of-Day consumption.
- Applicable duties, adjustments, rebates and subsidies.

Only tariffs that are verified, approved, and effective for the selected billing date should be used in production calculations.

Each tariff record should maintain:

- Official tariff source.
- Source URL.
- Effective start and end dates.
- Verification status.
- Approval status.
- Last verification date.

**Important:** Demo tariff values must never be presented as official electricity rates.

---

## 8. Custom Charges

The initial calculator configuration includes:

| Charge | Default |
|---|---:|
| Meter rent | ₹20/month |
| Additional charge | ₹100 |
| Custom fixed percentage | 5% |

These are configurable demonstration defaults, not claims about official DISCOM charges. The 5% percentage is a custom user-defined setting and must be shown separately from official tariff components.

---

## 9. Payment & BBPS Integration

### Razorpay

Razorpay is used for:

- Payment order creation.
- Checkout integration.
- Payment signature verification.
- Payment status retrieval.
- Webhook verification.
- Refund initiation.

Configure the following in `backend/.env`:

```dotenv
RAZORPAY_KEY_ID=
RAZORPAY_KEY_SECRET=
RAZORPAY_WEBHOOK_SECRET=
RAZORPAY_ENVIRONMENT=test
```

### BBPS

An authorised BBPS partner/provider is required for:

- Electricity biller discovery.
- Consumer validation.
- Current bill fetching.
- Bill payment submission.
- Payment status enquiry.

Provider credentials and API endpoints must be obtained from the authorised integration partner. The current BBPS service is an adapter foundation, not a live provider integration.

A successful Razorpay payment alone must not be treated as successful electricity bill settlement. Generate a receipt only after the provider confirms bill payment success.

---

## 10. Security Guidelines

- Never commit `.env` to Git.
- Never expose Razorpay secret keys in frontend code.
- Hash passwords using Argon2.
- Verify payment signatures on the backend.
- Validate Razorpay webhooks using the raw request body.
- Implement authentication and role-based access control.
- Protect admin endpoints.
- Validate tariff changes and maintain audit logs.
- Use HTTPS in production.
- Add rate limiting and request validation.
- Implement payment idempotency and reconciliation.
- Restrict payment and receipt access to authorised users.

---

## 11. Current Development Status

| Module | Status |
|---|---|
| Frontend foundation | In progress |
| Responsive UI | Foundation available |
| FastAPI backend | Foundation available |
| PostgreSQL schema | Initial version available |
| State and UT seed data | Available |
| Odisha DISCOM seed data | Initial entries available |
| Tariff engine | Foundation available |
| Official verified tariff database | Pending |
| User authentication | Pending |
| BBPS live integration | Pending |
| Razorpay live integration | Pending |
| Payment reconciliation | Pending |
| Production deployment | Pending |

---

## 12. Future Roadmap

**Phase 1 – Foundation**
- Complete frontend and backend.
- Connect PostgreSQL.
- Validate calculator APIs.

**Phase 2 – Authentication**
- Consumer registration and login.
- Admin and super-admin access.
- Secure API permissions.

**Phase 3 – Tariff Management**
- Official tariff data collection.
- Multi-DISCOM support.
- Tariff approval workflow.

**Phase 4 – Bill Fetching**
- Authorised BBPS provider onboarding.
- Consumer validation.
- Current bill retrieval.

**Phase 5 – Online Payments**
- Razorpay integration.
- Payment verification.
- Bill settlement confirmation.
- Digital receipts and reconciliation.

**Phase 6 – Nationwide Expansion**
- Add DISCOMs across India.
- Support all applicable tariff categories.
- Add multilingual support: English, Odia and Hindi.
- Production deployment and monitoring.

---

## 13. Contribution Guidelines

1. Create a new branch for each feature.
2. Follow the existing folder structure.
3. Keep API logic in routers and business logic in services.
4. Add tests for new functionality.
5. Never commit API keys, passwords, or private credentials.
6. Update this README when project architecture changes.

---

## 14. Disclaimer

PowerBill India is an independent software project. It is not an official government electricity billing platform or a DISCOM-owned service.

Estimated bills are informational calculations based on the tariff data and configuration selected. Actual payable amounts are determined by the relevant electricity distribution company.

Live bill fetching and payment require authorised provider integrations.

---

## 15. Project Information

**Project:** PowerBill India  
**Category:** Electricity Bill Calculator & Payment Platform  
**Frontend:** HTML, CSS, JavaScript  
**Backend:** Python FastAPI  
**Database:** PostgreSQL  
**Payment Gateway:** Razorpay  
**Bill Integration:** Authorised BBPS Provider  
**Initial Launch Focus:** Odisha, India  
**Expansion Goal:** All Indian States and Union Territories

**Built to make electricity billing simpler, smarter and more accessible across India.**