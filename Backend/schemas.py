
"""
=========================================================
POWERBILL INDIA
Pydantic API Schemas

File: backend/schemas.py

Features:
- Authentication schemas
- Consumer schemas
- State and DISCOM schemas
- Tariff and tariff slab schemas
- Electricity calculation schemas
- BBPS bill schemas
- Razorpay payment schemas
- Receipt schemas
- Admin settings schemas

Pydantic Version: 2.x
=========================================================
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Optional, Literal, Any

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


# ========================================================
# 1. COMMON BASE SCHEMA
# ========================================================

class BaseSchema(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class MessageResponse(BaseSchema):

    success: bool = True

    message: str


# ========================================================
# 2. AUTHENTICATION SCHEMAS
# ========================================================

class UserRegister(BaseSchema):

    full_name: str = Field(
        min_length=2,
        max_length=150
    )

    email: EmailStr

    mobile_number: Optional[str] = Field(
        default=None,
        min_length=10,
        max_length=20
    )

    password: str = Field(
        min_length=12,
        max_length=128
    )

    @field_validator("mobile_number")
    @classmethod
    def validate_mobile(cls, value):

        if value is None:
            return value

        cleaned = value.replace("+", "").replace(" ", "").replace("-", "")

        if not cleaned.isdigit():
            raise ValueError("Invalid mobile number.")

        if len(cleaned) < 10 or len(cleaned) > 15:
            raise ValueError("Invalid mobile number length.")

        return value


class UserLogin(BaseSchema):

    email: EmailStr

    password: str = Field(
        min_length=1,
        max_length=128
    )


class UserResponse(BaseSchema):

    id: int

    full_name: str

    email: EmailStr

    mobile_number: Optional[str] = None

    role: str

    is_active: bool

    is_verified: bool

    created_at: datetime


class TokenResponse(BaseSchema):

    access_token: str

    token_type: str = "bearer"

    expires_in: int


# ========================================================
# 3. STATE SCHEMAS
# ========================================================

class StateCreate(BaseSchema):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    code: str = Field(
        min_length=2,
        max_length=10
    )

    region_type: Literal["STATE", "UT"] = "STATE"

    is_active: bool = True


class StateResponse(BaseSchema):

    id: int

    name: str

    code: str

    region_type: str

    is_active: bool


# ========================================================
# 4. DISCOM SCHEMAS
# ========================================================

class DiscomCreate(BaseSchema):

    state_id: int = Field(gt=0)

    name: str = Field(
        min_length=2,
        max_length=200
    )

    code: str = Field(
        min_length=2,
        max_length=50
    )

    description: Optional[str] = None

    discom_type: str = "DISTRIBUTION"

    official_website: Optional[str] = Field(
        default=None,
        max_length=500
    )

    consumer_portal_url: Optional[str] = Field(
        default=None,
        max_length=500
    )

    bbps_biller_id: Optional[str] = Field(
        default=None,
        max_length=100
    )

    is_active: bool = True


class DiscomUpdate(BaseSchema):

    name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=200
    )

    description: Optional[str] = None

    official_website: Optional[str] = None

    consumer_portal_url: Optional[str] = None

    is_active: Optional[bool] = None


class DiscomResponse(BaseSchema):

    id: int

    state_id: int

    name: str

    code: str

    discom_type: str

    official_website: Optional[str] = None

    consumer_portal_url: Optional[str] = None

    integration_status: str

    is_active: bool


# ========================================================
# 5. CONSUMER CATEGORY SCHEMAS
# ========================================================

class ConsumerCategoryCreate(BaseSchema):

    name: str = Field(
        min_length=2,
        max_length=150
    )

    code: str = Field(
        min_length=2,
        max_length=50
    )

    description: Optional[str] = None

    is_active: bool = True


class ConsumerCategoryResponse(BaseSchema):

    id: int

    name: str

    code: str

    description: Optional[str] = None

    is_active: bool


# ========================================================
# 6. TARIFF SLAB SCHEMAS
# ========================================================

class TariffSlabCreate(BaseSchema):

    minimum_units: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=3
    )

    maximum_units: Optional[Decimal] = Field(
        default=None,
        ge=0,
        max_digits=12,
        decimal_places=3
    )

    rate_per_unit: Decimal = Field(
        ge=0,
        max_digits=12,
        decimal_places=4
    )

    slab_label: Optional[str] = Field(
        default=None,
        max_length=100
    )

    @model_validator(mode="after")
    def validate_slab_range(self):

        if (
            self.maximum_units is not None
            and self.maximum_units < self.minimum_units
        ):
            raise ValueError(
                "Maximum units cannot be less than minimum units."
            )

        return self


class TariffSlabResponse(BaseSchema):

    id: int

    tariff_id: int

    minimum_units: Decimal

    maximum_units: Optional[Decimal] = None

    rate_per_unit: Decimal

    slab_label: Optional[str] = None


# ========================================================
# 7. TARIFF SCHEMAS
# ========================================================

class TariffCreate(BaseSchema):

    state_id: int = Field(gt=0)

    discom_id: int = Field(gt=0)

    category_id: int = Field(gt=0)

    tariff_name: str = Field(
        min_length=2,
        max_length=200
    )

    supply_type: Literal["LT", "HT", "EHT"]

    billing_cycle: Literal[
        "MONTHLY",
        "BIMONTHLY"
    ] = "MONTHLY"

    meter_type: Optional[str] = None

    phase_type: Optional[str] = None

    fixed_charge: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    demand_charge: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=2
    )

    electricity_duty_percentage: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=8,
        decimal_places=4
    )

    fuel_adjustment_charge: Decimal = Field(
        default=Decimal("0"),
        ge=0,
        max_digits=12,
        decimal_places=4
    )

    power_factor_minimum: Optional[Decimal] = Field(
        default=None,
        ge=0,
        le=1,
        max_digits=6,
        decimal_places=4
    )

    effective_from: date

    effective_to: Optional[date] = None

    source_name: Optional[str] = None

    source_url: Optional[str] = None

    tariff_metadata: Optional[dict[str, Any]] = None

    slabs: list[TariffSlabCreate] = Field(
        min_length=1,
        max_length=100
    )

    @model_validator(mode="after")
    def validate_tariff(self):

        if (
            self.effective_to is not None
            and self.effective_to < self.effective_from
        ):
            raise ValueError(
                "Tariff expiry cannot be before its effective date."
            )

        ordered = sorted(
            self.slabs,
            key=lambda slab: slab.minimum_units
        )

        for index, slab in enumerate(ordered):

            if index == 0 and slab.minimum_units != 0:
                raise ValueError(
                    "The first progressive slab must start at zero."
                )

            if index < len(ordered) - 1:

                next_slab = ordered[index + 1]

                if slab.maximum_units is None:
                    raise ValueError(
                        "Only the final tariff slab may be open-ended."
                    )

                if slab.maximum_units + Decimal("1") != next_slab.minimum_units:
                    raise ValueError(
                        "Tariff slabs must be consecutive and non-overlapping."
                    )

        if ordered[-1].maximum_units is not None:
            raise ValueError(
                "The final tariff slab must be open-ended."
            )

        return self


class TariffResponse(BaseSchema):

    id: int

    state_id: int

    discom_id: int

    category_id: int

    tariff_name: str

    supply_type: str

    billing_cycle: str

    fixed_charge: Decimal

    demand_charge: Decimal

    electricity_duty_percentage: Decimal

    fuel_adjustment_charge: Decimal

    effective_from: date

    effective_to: Optional[date] = None

    verification_status: str

    approval_status: str

    slabs: list[TariffSlabResponse] = []


# ========================================================
# 8. ELECTRICITY CALCULATOR SCHEMAS
# ========================================================

class TodConsumption(BaseSchema):

    normal_units: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    peak_units: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    off_peak_units: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    solar_units: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )


class CustomCharges(BaseSchema):

    enabled: bool = False

    meter_rent: Decimal = Field(
        default=Decimal("20"),
        ge=0
    )

    additional_charge: Decimal = Field(
        default=Decimal("100"),
        ge=0
    )

    fixed_percentage: Decimal = Field(
        default=Decimal("5"),
        ge=0,
        le=100
    )


class BillCalculationRequest(BaseSchema):

    state_id: int = Field(gt=0)

    discom_id: int = Field(gt=0)

    category_id: int = Field(gt=0)

    tariff_id: Optional[int] = Field(
        default=None,
        gt=0
    )

    supply_type: Literal["LT", "HT", "EHT"]

    phase_type: Optional[str] = None

    meter_type: Optional[str] = None

    billing_cycle: Literal[
        "MONTHLY",
        "BIMONTHLY"
    ] = "MONTHLY"

    previous_reading: Decimal = Field(ge=0)

    current_reading: Decimal = Field(ge=0)

    billing_date: date

    sanctioned_load_kw: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    contract_demand_kva: Optional[Decimal] = Field(
        default=None,
        ge=0
    )

    power_factor: Optional[Decimal] = Field(
        default=None,
        gt=0,
        le=1
    )

    tod_consumption: Optional[TodConsumption] = None

    custom_charges: CustomCharges = Field(
        default_factory=CustomCharges
    )

    other_charges: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    rebate: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    subsidy: Decimal = Field(
        default=Decimal("0"),
        ge=0
    )

    @model_validator(mode="after")
    def validate_readings(self):

        if self.current_reading < self.previous_reading:
            raise ValueError(
                "Current meter reading cannot be lower than previous reading."
            )

        if self.tod_consumption is not None:

            tod_total = (
                self.tod_consumption.normal_units
                + self.tod_consumption.peak_units
                + self.tod_consumption.off_peak_units
                + self.tod_consumption.solar_units
            )

            total = self.current_reading - self.previous_reading

            if tod_total != total:
                raise ValueError(
                    "Time-of-day consumption must equal total meter consumption."
                )

        return self


class BillCalculationResponse(BaseSchema):

    success: bool = True

    tariff_id: int

    tariff_verification_status: str

    consumption_units: Decimal

    energy_charge: Decimal

    fixed_charge: Decimal

    demand_charge: Decimal

    electricity_duty: Decimal

    fuel_adjustment_charge: Decimal

    meter_rent: Decimal

    additional_charge: Decimal

    custom_fixed_charge: Decimal

    other_charges: Decimal

    rebate: Decimal

    subsidy: Decimal

    total_amount: Decimal

    currency: str = "INR"

    calculation_notice: Optional[str] = None


# ========================================================
# 9. BBPS BILL FETCH SCHEMAS
# ========================================================

class BillFetchRequest(BaseSchema):

    state_id: int = Field(gt=0)

    discom_id: int = Field(gt=0)

    consumer_number: str = Field(
        min_length=3,
        max_length=100
    )

    mobile_number: Optional[str] = Field(
        default=None,
        max_length=20
    )

    email: Optional[EmailStr] = None


class CurrentBillResponse(BaseSchema):

    consumer_name: Optional[str] = None

    consumer_number: str

    discom_name: str

    billing_period: Optional[str] = None

    bill_date: Optional[date] = None

    due_date: Optional[date] = None

    current_bill_amount: Decimal

    outstanding_amount: Decimal

    bill_status: str

    bill_reference: Optional[str] = None

    fetched_at: datetime


class BillFetchResponse(BaseSchema):

    success: bool

    message: str

    bill: Optional[CurrentBillResponse] = None


# ========================================================
# 10. PAYMENT ORDER SCHEMAS
# ========================================================

class PaymentOrderRequest(BaseSchema):

    bill_id: int = Field(gt=0)

    amount: Decimal = Field(
        gt=0,
        max_digits=14,
        decimal_places=2
    )

    currency: Literal["INR"] = "INR"


class PaymentOrderResponse(BaseSchema):

    success: bool

    order_id: str

    amount: int

    currency: str = "INR"

    key_id: str


# ========================================================
# 11. PAYMENT VERIFICATION SCHEMAS
# ========================================================

class PaymentVerificationRequest(BaseSchema):

    razorpay_order_id: str = Field(
        min_length=5,
        max_length=150
    )

    razorpay_payment_id: str = Field(
        min_length=5,
        max_length=150
    )

    razorpay_signature: str = Field(
        min_length=10,
        max_length=500
    )


class PaymentVerificationResponse(BaseSchema):

    success: bool

    payment_status: Literal[
        "SUCCESS",
        "FAILED",
        "PENDING"
    ]

    bill_payment_status: Literal[
        "SUCCESS",
        "FAILED",
        "PENDING",
        "UNKNOWN"
    ]

    message: str

    transaction_reference: Optional[str] = None


# ========================================================
# 12. RAZORPAY WEBHOOK SCHEMA
# ========================================================

class RazorpayWebhookEvent(BaseSchema):

    event: str

    payload: dict[str, Any]

    created_at: Optional[int] = None


# ========================================================
# 13. PAYMENT RECEIPT SCHEMAS
# ========================================================

class PaymentReceiptResponse(BaseSchema):

    receipt_number: str

    consumer_name: Optional[str] = None

    consumer_number: str

    discom_name: str

    amount_paid: Decimal

    currency: str

    receipt_status: str

    issued_at: datetime


# ========================================================
# 14. ADMIN DASHBOARD SCHEMAS
# ========================================================

class AdminDashboardResponse(BaseSchema):

    total_discoms: int = 0

    total_tariffs: int = 0

    total_categories: int = 0

    active_discoms: int = 0

    pending_tariffs: int = 0


# ========================================================
# 15. TARIFF APPROVAL SCHEMA
# ========================================================

class TariffApprovalRequest(BaseSchema):

    approval_status: Literal[
        "PENDING",
        "APPROVED",
        "REJECTED"
    ]

    verification_status: Literal[
        "UNVERIFIED",
        "VERIFIED",
        "EXPIRED"
    ]

    remarks: Optional[str] = Field(
        default=None,
        max_length=2000
    )


# ========================================================
# 16. SYSTEM SETTINGS SCHEMAS
# ========================================================

class SystemSettingsUpdate(BaseSchema):

    meter_rent: Decimal = Field(
        default=Decimal("20"),
        ge=0
    )

    additional_charge: Decimal = Field(
        default=Decimal("100"),
        ge=0
    )

    custom_fixed_percentage: Decimal = Field(
        default=Decimal("5"),
        ge=0,
        le=100
    )

    currency: Literal["INR"] = "INR"

    default_language: Literal[
        "English",
        "Odia",
        "Hindi"
    ] = "English"


class SystemSettingsResponse(BaseSchema):

    meter_rent: Decimal

    additional_charge: Decimal

    custom_fixed_percentage: Decimal

    currency: str

    default_language: str


# ========================================================
# 17. PAGINATION SCHEMA
# ========================================================

class PaginationResponse(BaseSchema):

    total: int

    page: int

    page_size: int

    total_pages: int


# ========================================================
# 18. API ERROR RESPONSE
# ========================================================

class ErrorResponse(BaseSchema):

    success: bool = False

    message: str

    errors: Optional[list[dict[str, Any]]] = None


# ========================================================
# END OF SCHEMAS
# ========================================================
