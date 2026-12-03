
-- =========================================================
-- POWERBILL INDIA
-- PostgreSQL Database Schema
-- Version: 1.0
-- =========================================================

-- Create database separately:
-- CREATE DATABASE powerbill_india;

-- Connect to powerbill_india before executing this file.


-- =========================================================
-- 1. USERS
-- =========================================================

CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,

    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    mobile VARCHAR(20) UNIQUE,

    password_hash TEXT NOT NULL,

    role VARCHAR(30) NOT NULL DEFAULT 'consumer'
        CHECK (role IN ('consumer', 'admin', 'super_admin')),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================================
-- 2. STATES AND UNION TERRITORIES
-- =========================================================

CREATE TABLE IF NOT EXISTS states (
    id BIGSERIAL PRIMARY KEY,

    name VARCHAR(120) NOT NULL UNIQUE,
    code VARCHAR(10) NOT NULL UNIQUE,

    region_type VARCHAR(20) NOT NULL
        CHECK (region_type IN ('STATE', 'UT')),

    active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================================
-- 3. ELECTRICITY DISTRIBUTION COMPANIES (DISCOMS)
-- =========================================================

CREATE TABLE IF NOT EXISTS discoms (
    id BIGSERIAL PRIMARY KEY,

    state_id BIGINT NOT NULL
        REFERENCES states(id),

    name VARCHAR(200) NOT NULL,
    code VARCHAR(30) NOT NULL UNIQUE,

    description TEXT,

    discom_type VARCHAR(50),

    official_website VARCHAR(500),
    consumer_portal_url VARCHAR(500),

    bbps_biller_id VARCHAR(100),

    integration_status VARCHAR(30) NOT NULL DEFAULT 'NOT_CONFIGURED'
        CHECK (
            integration_status IN (
                'NOT_CONFIGURED',
                'TESTING',
                'ACTIVE',
                'SUSPENDED'
            )
        ),

    active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================================
-- 4. CONSUMER CATEGORIES
-- =========================================================

CREATE TABLE IF NOT EXISTS consumer_categories (
    id BIGSERIAL PRIMARY KEY,

    name VARCHAR(150) NOT NULL,
    code VARCHAR(50) NOT NULL UNIQUE,

    description TEXT,

    active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================================
-- 5. ELECTRICITY TARIFFS
-- =========================================================

CREATE TABLE IF NOT EXISTS tariffs (
    id BIGSERIAL PRIMARY KEY,

    state_id BIGINT NOT NULL
        REFERENCES states(id),

    discom_id BIGINT NOT NULL
        REFERENCES discoms(id),

    category_id BIGINT NOT NULL
        REFERENCES consumer_categories(id),

    tariff_name VARCHAR(200) NOT NULL,

    supply_type VARCHAR(10) NOT NULL
        CHECK (supply_type IN ('LT', 'HT', 'EHT')),

    billing_cycle VARCHAR(20) NOT NULL
        CHECK (billing_cycle IN ('monthly', 'bimonthly')),

    meter_type VARCHAR(30),
    phase_type VARCHAR(30),

    -- Flat rate, when the tariff is not slab-based.
    rate_per_unit NUMERIC(12, 4),

    -- Official fixed and demand charges.
    fixed_charge NUMERIC(12, 2) NOT NULL DEFAULT 0,
    demand_charge NUMERIC(12, 4) NOT NULL DEFAULT 0,

    electricity_duty_percent NUMERIC(8, 4) NOT NULL DEFAULT 0,

    -- Interpret this field according to the tariff configuration.
    fuel_adjustment_charge NUMERIC(12, 4) NOT NULL DEFAULT 0,

    pf_minimum NUMERIC(6, 4),

    effective_from DATE NOT NULL,
    effective_to DATE,

    source_name VARCHAR(255),
    source_url TEXT,

    verification_status VARCHAR(20) NOT NULL DEFAULT 'UNVERIFIED'
        CHECK (
            verification_status IN (
                'UNVERIFIED',
                'VERIFIED',
                'EXPIRED'
            )
        ),

    approval_status VARCHAR(20) NOT NULL DEFAULT 'DRAFT'
        CHECK (
            approval_status IN (
                'DRAFT',
                'PENDING',
                'APPROVED',
                'REJECTED'
            )
        ),

    verified_at TIMESTAMPTZ,
    approved_at TIMESTAMPTZ,

    approved_by BIGINT
        REFERENCES users(id),

    tariff_metadata JSONB NOT NULL DEFAULT '{}'::jsonb,

    active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_tariff_dates
        CHECK (
            effective_to IS NULL
            OR effective_to >= effective_from
        ),

    CONSTRAINT valid_tariff_rate
        CHECK (
            rate_per_unit IS NULL
            OR rate_per_unit >= 0
        ),

    CONSTRAINT valid_tariff_charges
        CHECK (
            fixed_charge >= 0
            AND demand_charge >= 0
            AND fuel_adjustment_charge >= 0
            AND electricity_duty_percent >= 0
        )
);


-- =========================================================
-- 6. TARIFF SLABS
-- =========================================================

CREATE TABLE IF NOT EXISTS tariff_slabs (
    id BIGSERIAL PRIMARY KEY,

    tariff_id BIGINT NOT NULL
        REFERENCES tariffs(id) ON DELETE CASCADE,

    min_units NUMERIC(12, 3) NOT NULL DEFAULT 0,

    max_units NUMERIC(12, 3),

    rate_per_unit NUMERIC(12, 4) NOT NULL,

    slab_label VARCHAR(100),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_slab_range
        CHECK (
            min_units >= 0
            AND (
                max_units IS NULL
                OR max_units > min_units
            )
        ),

    CONSTRAINT valid_slab_rate
        CHECK (rate_per_unit >= 0)
);


-- =========================================================
-- 7. CURRENT ELECTRICITY BILLS
-- =========================================================

CREATE TABLE IF NOT EXISTS bills (
    id BIGSERIAL PRIMARY KEY,

    user_id BIGINT
        REFERENCES users(id),

    state_id BIGINT NOT NULL
        REFERENCES states(id),

    discom_id BIGINT NOT NULL
        REFERENCES discoms(id),

    consumer_number VARCHAR(120) NOT NULL,
    consumer_name VARCHAR(200),

    bill_reference VARCHAR(150),

    billing_period VARCHAR(100),

    bill_date DATE,
    due_date DATE,

    current_bill_amount NUMERIC(14, 2) NOT NULL,
    outstanding_amount NUMERIC(14, 2) NOT NULL,

    bill_status VARCHAR(20) NOT NULL DEFAULT 'FETCHED'
        CHECK (
            bill_status IN (
                'FETCHED',
                'PENDING',
                'PAID',
                'EXPIRED',
                'FAILED'
            )
        ),

    provider_reference VARCHAR(200),

    provider_response JSONB,

    fetched_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_bill_amounts
        CHECK (
            current_bill_amount >= 0
            AND outstanding_amount >= 0
        )
);


-- =========================================================
-- 8. PAYMENTS
-- =========================================================

CREATE TABLE IF NOT EXISTS payments (
    id BIGSERIAL PRIMARY KEY,

    bill_id BIGINT NOT NULL
        REFERENCES bills(id),

    user_id BIGINT
        REFERENCES users(id),

    gateway VARCHAR(50) NOT NULL DEFAULT 'RAZORPAY',

    gateway_order_id VARCHAR(150) UNIQUE,
    gateway_payment_id VARCHAR(150) UNIQUE,

    gateway_signature TEXT,

    transaction_reference VARCHAR(200),

    amount NUMERIC(14, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',

    payment_status VARCHAR(20) NOT NULL DEFAULT 'CREATED'
        CHECK (
            payment_status IN (
                'CREATED',
                'PENDING',
                'SUCCESS',
                'FAILED',
                'REFUNDED'
            )
        ),

    bill_payment_status VARCHAR(20) NOT NULL DEFAULT 'NOT_INITIATED'
        CHECK (
            bill_payment_status IN (
                'NOT_INITIATED',
                'PENDING',
                'SUCCESS',
                'FAILED',
                'UNKNOWN'
            )
        ),

    failure_reason TEXT,

    webhook_verified BOOLEAN NOT NULL DEFAULT FALSE,

    gateway_response JSONB,

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    paid_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_payment_amount
        CHECK (amount > 0)
);


-- =========================================================
-- 9. PAYMENT RECEIPTS
-- =========================================================

CREATE TABLE IF NOT EXISTS payment_receipts (
    id BIGSERIAL PRIMARY KEY,

    payment_id BIGINT NOT NULL UNIQUE
        REFERENCES payments(id),

    receipt_number VARCHAR(100) NOT NULL UNIQUE,

    consumer_name VARCHAR(200),
    consumer_number VARCHAR(120),

    discom VARCHAR(200),

    amount NUMERIC(14, 2) NOT NULL,
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',

    status VARCHAR(20) NOT NULL DEFAULT 'GENERATED'
        CHECK (
            status IN ('GENERATED', 'CANCELLED')
        ),

    issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT valid_receipt_amount
        CHECK (amount > 0)
);


-- =========================================================
-- 10. ADMIN AUDIT LOGS
-- =========================================================

CREATE TABLE IF NOT EXISTS admin_audit_logs (
    id BIGSERIAL PRIMARY KEY,

    admin_user_id BIGINT
        REFERENCES users(id),

    action VARCHAR(150) NOT NULL,

    entity_type VARCHAR(100),
    entity_id VARCHAR(100),

    description TEXT,

    old_values JSONB,
    new_values JSONB,

    ip_address VARCHAR(60),

    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =========================================================
-- 11. PERFORMANCE INDEXES
-- =========================================================

CREATE INDEX IF NOT EXISTS idx_discoms_state_id
    ON discoms(state_id);

CREATE INDEX IF NOT EXISTS idx_tariffs_state_discom
    ON tariffs(state_id, discom_id);

CREATE INDEX IF NOT EXISTS idx_tariffs_category
    ON tariffs(category_id);

CREATE INDEX IF NOT EXISTS idx_tariffs_effective_dates
    ON tariffs(effective_from, effective_to);

CREATE INDEX IF NOT EXISTS idx_tariffs_approval
    ON tariffs(approval_status, verification_status, active);

CREATE INDEX IF NOT EXISTS idx_tariff_slabs_tariff_id
    ON tariff_slabs(tariff_id);

CREATE INDEX IF NOT EXISTS idx_bills_user_id
    ON bills(user_id);

CREATE INDEX IF NOT EXISTS idx_bills_consumer_number
    ON bills(consumer_number);

CREATE INDEX IF NOT EXISTS idx_bills_discom_id
    ON bills(discom_id);

CREATE INDEX IF NOT EXISTS idx_bills_status
    ON bills(bill_status);

CREATE INDEX IF NOT EXISTS idx_payments_bill_id
    ON payments(bill_id);

CREATE INDEX IF NOT EXISTS idx_payments_user_id
    ON payments(user_id);

CREATE INDEX IF NOT EXISTS idx_payments_status
    ON payments(payment_status, bill_payment_status);

CREATE INDEX IF NOT EXISTS idx_receipts_number
    ON payment_receipts(receipt_number);

CREATE INDEX IF NOT EXISTS idx_admin_audit_user
    ON admin_audit_logs(admin_user_id);

CREATE INDEX IF NOT EXISTS idx_admin_audit_created
    ON admin_audit_logs(created_at);


-- =========================================================
-- 12. DATABASE INITIALISATION COMPLETE
-- =========================================================

SELECT 'PowerBill India database schema created successfully.'
AS installation_status;
