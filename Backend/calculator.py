
"""
PowerBill India
File: backend/routers/calculator.py

Purpose:
    - Calculate current electricity bills.
    - Validate state, DISCOM and consumer category.
    - Retrieve approved and verified tariffs.
    - Validate meter readings.
    - Connect to the tariff calculation engine.
    - Return a detailed bill estimate.

Security:
    This is a public calculation endpoint.
    It does not fetch actual utility bills or process payments.

Important:
    Only approved, verified and effective tariffs are accepted.
"""

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import State, Discom, ConsumerCategory, Tariff
from schemas import (
    BillCalculationRequest,
    BillCalculationResponse
)

from services.tariff_engine import calculate_electricity_bill


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/calculator",
    tags=["Electricity Bill Calculator"]
)


# ============================================
# HELPER: FIND AND VALIDATE TARIFF
# ============================================

def get_verified_tariff(
    db: Session,
    request: BillCalculationRequest
):
    """
    Find a tariff matching the selected connection.

    Only approved, verified and effective tariffs
    can be used for production calculations.
    """

    # Validate state
    state = (
        db.query(State)
        .filter(
            State.code == request.state_code.strip().upper(),
            State.active.is_(True)
        )
        .first()
    )

    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected state or Union Territory was not found."
        )

    # Validate DISCOM belongs to selected state
    discom = (
        db.query(Discom)
        .filter(
            Discom.code == request.discom_code.strip().upper(),
            Discom.state_id == state.id,
            Discom.active.is_(True)
        )
        .first()
    )

    if not discom:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected DISCOM was not found in this state."
        )

    # Validate consumer category
    category = (
        db.query(ConsumerCategory)
        .filter(
            ConsumerCategory.code
            == request.category_code.strip().upper(),
            ConsumerCategory.active.is_(True)
        )
        .first()
    )

    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected consumer category was not found."
        )

    # Validate supply type
    supply_type = request.supply_type.strip().upper()

    if supply_type not in {"LT", "HT", "EHT"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Supply type must be LT, HT or EHT."
        )

    # Validate billing cycle
    billing_cycle = request.billing_cycle.strip().lower()

    if billing_cycle not in {"monthly", "bimonthly"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Billing cycle must be monthly or bimonthly."
        )

    # Use the tariff ID when supplied; otherwise find
    # a matching tariff from the selected connection.
    billing_date = request.billing_date or date.today()

    query = db.query(Tariff).filter(
        Tariff.state_id == state.id,
        Tariff.discom_id == discom.id,
        Tariff.category_id == category.id,
        Tariff.supply_type == supply_type,
        Tariff.billing_cycle == billing_cycle,
        Tariff.active.is_(True),
        Tariff.approval_status == "APPROVED",
        Tariff.verification_status == "VERIFIED",
        Tariff.effective_from <= billing_date,
        (
            (Tariff.effective_to.is_(None))
            | (Tariff.effective_to >= billing_date)
        )
    )

    if request.tariff_id is not None:
        query = query.filter(
            Tariff.id == request.tariff_id
        )

    tariff = (
        query
        .order_by(Tariff.effective_from.desc())
        .first()
    )

    if not tariff:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={
                "message": (
                    "No approved and verified tariff is available "
                    "for the selected connection and billing date."
                ),
                "calculation_enabled": False
            }
        )

    return tariff, state, discom, category


# ============================================
# HELPER: VALIDATE METER READINGS
# ============================================

def validate_meter_readings(
    request: BillCalculationRequest
):
    """
    Validate current and previous meter readings.
    """

    previous = Decimal(str(request.previous_reading))
    current = Decimal(str(request.current_reading))

    if previous < 0 or current < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Meter readings cannot be negative."
        )

    if current < previous:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Current reading cannot be lower than "
                "the previous reading. For meter rollover, "
                "submit a properly adjusted consumption value."
            )
        )

    consumption = current - previous

    return consumption


# ============================================
# POST: CALCULATE ELECTRICITY BILL
# ============================================

@router.post(
    "/calculate",
    response_model=BillCalculationResponse,
    summary="Calculate an electricity bill",
    status_code=status.HTTP_200_OK
)
def calculate_bill(
    request: BillCalculationRequest,
    db: Session = Depends(get_db)
):
    """
    Calculate an electricity bill using a verified tariff.

    Endpoint:
        POST /api/calculator/calculate

    The calculation engine must apply only the charges
    configured for the selected tariff.

    Custom charges are optional and are not official
    electricity utility tariff charges.
    """

    # 1. Validate readings
    consumption = validate_meter_readings(request)

    # 2. Validate tariff and connection
    tariff, state, discom, category = get_verified_tariff(
        db=db,
        request=request
    )

    # 3. Validate ToD consumption if provided
    if request.tod_consumption:
        tod_total = sum(
            (
                Decimal(str(item.units))
                for item in request.tod_consumption
            ),
            Decimal("0")
        )

        if tod_total != consumption:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "The sum of time-of-day consumption "
                    "must equal total meter consumption."
                )
            )

    # 4. Calculate bill through the tariff engine
    try:
        result = calculate_electricity_bill(
            request=request,
            tariff=tariff
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc)
        )

    except HTTPException:
        raise

    except Exception:
        # Do not expose internal database or provider errors.
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to calculate the electricity bill."
        )

    # 5. Return calculation details
    # The tariff engine returns a dictionary compatible
    # with BillCalculationResponse.

    if isinstance(result, dict):
        result.setdefault("state_name", state.name)
        result.setdefault("discom_name", discom.name)
        result.setdefault("consumer_category", category.name)
        result.setdefault("tariff_id", tariff.id)
        result.setdefault("consumption_units", consumption)
        result.setdefault(
            "tariff_verification_status",
            tariff.verification_status
        )

    return result


# ============================================
# GET: CALCULATOR SERVICE STATUS
# ============================================

@router.get(
    "/status",
    summary="Check calculator service status"
)
def calculator_status():
    """
    Check whether the calculator API is responding.
    """

    return {
        "success": True,
        "service": "PowerBill India Electricity Calculator",
        "status": "operational",
        "calculation_mode": "verified_tariff_only",
        "supports_custom_charges": True,
        "historical_bill_display": False
    }
