
"""
=========================================================
POWERBILL INDIA
SQLAlchemy Database Models

File: backend/models.py

Database: PostgreSQL
ORM: SQLAlchemy

Modules:
1. Users
2. States and Union Territories
3. DISCOMs
4. Consumer Categories
5. Tariffs
6. Tariff Slabs
7. Current Bills
8. Payments
9. Payment Receipts
10. Admin Audit Logs

=========================================================
"""

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    BigInteger,
    String,
    Text,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    CheckConstraint,
    JSON,
    func,
)

from sqlalchemy.orm import relationship

from database import Base


# ========================================================
# 1. USERS TABLE
# ========================================================

class User(Base):

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)

    full_name = Column(String(150), nullable=False)

    email = Column(
        String(255),
        unique=True,
        nullable=False,
        index=True
    )

    mobile_number = Column(
        String(20),
        unique=True,
        nullable=True,
        index=True
    )

    password_hash = Column(String(255), nullable=False)

    role = Column(
        String(30),
        nullable=False,
        default="consumer",
        index=True
    )

    is_active = Column(Boolean, default=True, nullable=False)

    is_verified = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    bills = relationship(
        "Bill",
        back_populates="user"
    )

    payments = relationship(
        "Payment",
        back_populates="user"
    )

    audit_logs = relationship(
        "AdminAuditLog",
        back_populates="admin"
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('consumer', 'admin', 'super_admin')",
            name="check_user_role"
        ),
    )


# ========================================================
# 2. STATES AND UNION TERRITORIES
# ========================================================

class State(Base):

    __tablename__ = "states"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(
        String(100),
        nullable=False,
        unique=True
    )

    code = Column(
        String(10),
        nullable=False,
        unique=True,
        index=True
    )

    region_type = Column(
        String(20),
        nullable=False,
        default="STATE"
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    discoms = relationship(
        "Discom",
        back_populates="state"
    )

    tariffs = relationship(
        "Tariff",
        back_populates="state"
    )

    bills = relationship(
        "Bill",
        back_populates="state"
    )

    __table_args__ = (
        CheckConstraint(
            "region_type IN ('STATE', 'UT')",
            name="check_region_type"
        ),
    )


# ========================================================
# 3. DISCOM TABLE
# ========================================================

class Discom(Base):

    __tablename__ = "discoms"

    id = Column(Integer, primary_key=True, index=True)

    state_id = Column(
        Integer,
        ForeignKey("states.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    name = Column(
        String(200),
        nullable=False
    )

    code = Column(
        String(50),
        nullable=False
    )

    description = Column(Text, nullable=True)

    discom_type = Column(
        String(50),
        default="DISTRIBUTION",
        nullable=False
    )

    official_website = Column(String(500), nullable=True)

    consumer_portal_url = Column(String(500), nullable=True)

    bbps_biller_id = Column(
        String(100),
        nullable=True,
        index=True
    )

    integration_status = Column(
        String(30),
        default="NOT_CONFIGURED",
        nullable=False
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    state = relationship(
        "State",
        back_populates="discoms"
    )

    tariffs = relationship(
        "Tariff",
        back_populates="discom"
    )

    bills = relationship(
        "Bill",
        back_populates="discom"
    )

    __table_args__ = (
        UniqueConstraint(
            "state_id",
            "code",
            name="uq_discom_state_code"
        ),

        CheckConstraint(
            "integration_status IN "
            "('NOT_CONFIGURED', 'TESTING', 'ACTIVE', 'SUSPENDED')",
            name="check_discom_integration_status"
        ),
    )


# ========================================================
# 4. CONSUMER CATEGORIES
# ========================================================

class ConsumerCategory(Base):

    __tablename__ = "consumer_categories"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(
        String(150),
        nullable=False,
        unique=True
    )

    code = Column(
        String(50),
        nullable=False,
        unique=True
    )

    description = Column(Text, nullable=True)

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    tariffs = relationship(
        "Tariff",
        back_populates="category"
    )


# ========================================================
# 5. TARIFF TABLE
# ========================================================

class Tariff(Base):

    __tablename__ = "tariffs"

    id = Column(Integer, primary_key=True, index=True)

    state_id = Column(
        Integer,
        ForeignKey("states.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    discom_id = Column(
        Integer,
        ForeignKey("discoms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    category_id = Column(
        Integer,
        ForeignKey(
            "consumer_categories.id",
            ondelete="RESTRICT"
        ),
        nullable=False,
        index=True
    )

    tariff_name = Column(
        String(200),
        nullable=False
    )

    supply_type = Column(
        String(20),
        nullable=False
    )

    billing_cycle = Column(
        String(30),
        default="MONTHLY",
        nullable=False
    )

    meter_type = Column(
        String(30),
        nullable=True
    )

    phase_type = Column(
        String(30),
        nullable=True
    )

    fixed_charge = Column(
        Numeric(12, 2),
        default=0,
        nullable=False
    )

    demand_charge = Column(
        Numeric(12, 2),
        default=0,
        nullable=False
    )

    electricity_duty_percentage = Column(
        Numeric(8, 4),
        default=0,
        nullable=False
    )

    fuel_adjustment_charge = Column(
        Numeric(12, 4),
        default=0,
        nullable=False
    )

    power_factor_minimum = Column(
        Numeric(6, 4),
        nullable=True
    )

    effective_from = Column(
        Date,
        nullable=False
    )

    effective_to = Column(
        Date,
        nullable=True
    )

    source_name = Column(
        String(255),
        nullable=True
    )

    source_url = Column(
        String(1000),
        nullable=True
    )

    verification_status = Column(
        String(30),
        default="UNVERIFIED",
        nullable=False
    )

    approval_status = Column(
        String(30),
        default="DRAFT",
        nullable=False
    )

    verified_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    approved_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    approved_by = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True
    )

    tariff_metadata = Column(
        JSON,
        nullable=True
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    state = relationship(
        "State",
        back_populates="tariffs"
    )

    discom = relationship(
        "Discom",
        back_populates="tariffs"
    )

    category = relationship(
        "ConsumerCategory",
        back_populates="tariffs"
    )

    slabs = relationship(
        "TariffSlab",
        back_populates="tariff",
        cascade="all, delete-orphan",
        order_by="TariffSlab.minimum_units"
    )

    approver = relationship(
        "User",
        foreign_keys=[approved_by]
    )

    __table_args__ = (

        CheckConstraint(
            "supply_type IN ('LT', 'HT', 'EHT')",
            name="check_tariff_supply_type"
        ),

        CheckConstraint(
            "billing_cycle IN ('MONTHLY', 'BIMONTHLY')",
            name="check_tariff_billing_cycle"
        ),

        CheckConstraint(
            "approval_status IN "
            "('DRAFT', 'PENDING', 'APPROVED', 'REJECTED')",
            name="check_tariff_approval_status"
        ),

        CheckConstraint(
            "verification_status IN "
            "('UNVERIFIED', 'VERIFIED', 'EXPIRED')",
            name="check_tariff_verification_status"
        ),

        CheckConstraint(
            "fixed_charge >= 0 AND demand_charge >= 0",
            name="check_tariff_charges"
        ),

        CheckConstraint(
            "electricity_duty_percentage >= 0",
            name="check_tariff_duty"
        ),

        CheckConstraint(
            "effective_to IS NULL OR effective_to >= effective_from",
            name="check_tariff_effective_dates"
        ),

        Index(
            "ix_tariff_lookup",
            "discom_id",
            "category_id",
            "supply_type",
            "effective_from"
        ),

    )


# ========================================================
# 6. TARIFF SLABS
# ========================================================

class TariffSlab(Base):

    __tablename__ = "tariff_slabs"

    id = Column(Integer, primary_key=True, index=True)

    tariff_id = Column(
        Integer,
        ForeignKey("tariffs.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    minimum_units = Column(
        Numeric(12, 3),
        nullable=False
    )

    maximum_units = Column(
        Numeric(12, 3),
        nullable=True
    )

    rate_per_unit = Column(
        Numeric(12, 4),
        nullable=False
    )

    slab_label = Column(
        String(100),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    tariff = relationship(
        "Tariff",
        back_populates="slabs"
    )

    __table_args__ = (

        CheckConstraint(
            "minimum_units >= 0",
            name="check_slab_minimum"
        ),

        CheckConstraint(
            "maximum_units IS NULL OR maximum_units >= minimum_units",
            name="check_slab_maximum"
        ),

        CheckConstraint(
            "rate_per_unit >= 0",
            name="check_slab_rate"
        ),

        UniqueConstraint(
            "tariff_id",
            "minimum_units",
            name="uq_tariff_slab_minimum"
        ),

    )


# ========================================================
# 7. CURRENT BILL RECORDS
# ========================================================

class Bill(Base):

    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    state_id = Column(
        Integer,
        ForeignKey("states.id", ondelete="RESTRICT"),
        nullable=False
    )

    discom_id = Column(
        Integer,
        ForeignKey("discoms.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    consumer_number = Column(
        String(100),
        nullable=False,
        index=True
    )

    consumer_name = Column(
        String(200),
        nullable=True
    )

    bill_reference = Column(
        String(150),
        nullable=True,
        unique=True
    )

    billing_period = Column(
        String(100),
        nullable=True
    )

    bill_date = Column(
        Date,
        nullable=True
    )

    due_date = Column(
        Date,
        nullable=True
    )

    current_bill_amount = Column(
        Numeric(14, 2),
        nullable=False
    )

    outstanding_amount = Column(
        Numeric(14, 2),
        nullable=False
    )

    bill_status = Column(
        String(30),
        default="FETCHED",
        nullable=False
    )

    provider_reference = Column(
        String(150),
        nullable=True
    )

    provider_response = Column(
        JSON,
        nullable=True
    )

    fetched_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    expires_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    user = relationship(
        "User",
        back_populates="bills"
    )

    state = relationship(
        "State",
        back_populates="bills"
    )

    discom = relationship(
        "Discom",
        back_populates="bills"
    )

    payments = relationship(
        "Payment",
        back_populates="bill"
    )

    __table_args__ = (

        CheckConstraint(
            "current_bill_amount >= 0 AND outstanding_amount >= 0",
            name="check_bill_amounts"
        ),

        CheckConstraint(
            "bill_status IN "
            "('FETCHED', 'PENDING', 'PAID', 'EXPIRED', 'FAILED')",
            name="check_bill_status"
        ),

        Index(
            "ix_bill_consumer_discom",
            "consumer_number",
            "discom_id"
        ),

    )


# ========================================================
# 8. PAYMENT TRANSACTIONS
# ========================================================

class Payment(Base):

    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    bill_id = Column(
        Integer,
        ForeignKey("bills.id", ondelete="RESTRICT"),
        nullable=False,
        index=True
    )

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    payment_gateway = Column(
        String(50),
        nullable=False,
        default="RAZORPAY"
    )

    gateway_order_id = Column(
        String(150),
        unique=True,
        nullable=True,
        index=True
    )

    gateway_payment_id = Column(
        String(150),
        unique=True,
        nullable=True,
        index=True
    )

    gateway_signature = Column(
        String(500),
        nullable=True
    )

    transaction_reference = Column(
        String(150),
        unique=True,
        nullable=True
    )

    amount = Column(
        Numeric(14, 2),
        nullable=False
    )

    currency = Column(
        String(10),
        default="INR",
        nullable=False
    )

    payment_status = Column(
        String(30),
        default="CREATED",
        nullable=False
    )

    bill_payment_status = Column(
        String(30),
        default="NOT_INITIATED",
        nullable=False
    )

    failure_reason = Column(
        Text,
        nullable=True
    )

    webhook_verified = Column(
        Boolean,
        default=False,
        nullable=False
    )

    gateway_response = Column(
        JSON,
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    paid_at = Column(
        DateTime(timezone=True),
        nullable=True
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    bill = relationship(
        "Bill",
        back_populates="payments"
    )

    user = relationship(
        "User",
        back_populates="payments"
    )

    receipt = relationship(
        "PaymentReceipt",
        back_populates="payment",
        uselist=False
    )

    __table_args__ = (

        CheckConstraint(
            "amount > 0",
            name="check_payment_amount"
        ),

        CheckConstraint(
            "payment_status IN "
            "('CREATED', 'PENDING', 'SUCCESS', 'FAILED', 'REFUNDED')",
            name="check_payment_status"
        ),

        CheckConstraint(
            "bill_payment_status IN "
            "('NOT_INITIATED', 'PENDING', 'SUCCESS', 'FAILED', 'UNKNOWN')",
            name="check_bill_payment_status"
        ),

    )


# ========================================================
# 9. PAYMENT RECEIPTS
# ========================================================

class PaymentReceipt(Base):

    __tablename__ = "payment_receipts"

    id = Column(Integer, primary_key=True, index=True)

    payment_id = Column(
        Integer,
        ForeignKey("payments.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    receipt_number = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True
    )

    consumer_name = Column(
        String(200),
        nullable=True
    )

    consumer_number = Column(
        String(100),
        nullable=False
    )

    discom_name = Column(
        String(200),
        nullable=False
    )

    amount_paid = Column(
        Numeric(14, 2),
        nullable=False
    )

    currency = Column(
        String(10),
        default="INR",
        nullable=False
    )

    receipt_status = Column(
        String(30),
        default="GENERATED",
        nullable=False
    )

    issued_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    payment = relationship(
        "Payment",
        back_populates="receipt"
    )

    __table_args__ = (

        CheckConstraint(
            "amount_paid > 0",
            name="check_receipt_amount"
        ),

        CheckConstraint(
            "receipt_status IN ('GENERATED', 'CANCELLED')",
            name="check_receipt_status"
        ),

    )


# ========================================================
# 10. ADMIN AUDIT LOGS
# ========================================================

class AdminAuditLog(Base):

    __tablename__ = "admin_audit_logs"

    id = Column(BigInteger, primary_key=True, index=True)

    admin_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    action = Column(
        String(100),
        nullable=False
    )

    entity_type = Column(
        String(100),
        nullable=False
    )

    entity_id = Column(
        String(100),
        nullable=True
    )

    description = Column(
        Text,
        nullable=True
    )

    old_values = Column(
        JSON,
        nullable=True
    )

    new_values = Column(
        JSON,
        nullable=True
    )

    ip_address = Column(
        String(50),
        nullable=True
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True
    )

    admin = relationship(
        "User",
        back_populates="audit_logs"
    )


# ========================================================
# 11. END OF MODELS
# ========================================================
