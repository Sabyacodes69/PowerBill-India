
"""
PowerBill India
File: backend/routers/bills.py

Purpose:
    - Fetch the current electricity bill through an authorised BBPS provider.
    - Validate state, DISCOM and consumer details.
    - Save the provider's current bill response.
    - Return current outstanding amount and due date.
    - Avoid exposing previous bill history.

Important:
    - This module does not calculate estimated bills.
    - This module does not process payments.
    - Actual BBPS provider credentials and integration are required.
"""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from models import State, Discom, Bill
from schemas import BillFetchRequest


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/bills",
    tags=["Electricity Bill Fetching"]
)


# ============================================
# HELPER: VALIDATE CONSUMER REQUEST
# ============================================

def validate_consumer_request(request: BillFetchRequest):
    """
    Validate consumer and connection information.
    """

    state_code = request.state_code.strip().upper()
    discom_code = request.discom_code.strip().upper()
    consumer_number = request.consumer_number.strip()

    if not state_code or not discom_code:
        raise HTTPException(
            status_code=400,
            detail="State and DISCOM are required."
        )

    if not consumer_number:
        raise HTTPException(
            status_code=400,
            detail="Consumer number is required."
        )

    if len(consumer_number) > 100:
        raise HTTPException(
            status_code=400,
            detail="Invalid consumer number."
        )

    return state_code, discom_code, consumer_number


# ============================================
# HELPER: VALIDATE PROVIDER BILL RESPONSE
# ============================================

def validate_provider_bill(provider_bill: dict):
    """
    Validate the normalized response returned by bbps_service.py.

    Expected normalized response:

    {
        "consumer_name": "Consumer Name",
        "consumer_number": "123456789",
        "bill_reference": "BILL123",
        "billing_period": "Current billing period",
        "bill_date": "2026-12-01",
        "due_date": "2026-12-15",
        "current_bill_amount": "1250.00",
        "outstanding_amount": "1250.00",
        "bill_status": "UNPAID",
        "provider_reference": "BBPS_REFERENCE",
        "expires_at": "2026-12-15T23:59:59+00:00"
    }
    """

    if not isinstance(provider_bill, dict):
        raise ValueError("Invalid BBPS provider response.")

    required_fields = [
        "consumer_number",
        "current_bill_amount",
        "outstanding_amount"
    ]

    for field in required_fields:
        if provider_bill.get(field) is None:
            raise ValueError(
                f"BBPS response is missing required field: {field}"
            )

    try:
        current_amount = Decimal(
            str(provider_bill["current_bill_amount"])
        )

        outstanding_amount = Decimal(
            str(provider_bill["outstanding_amount"])
        )

    except (InvalidOperation, TypeError):
        raise ValueError("Invalid amount returned by BBPS provider.")

    if (
        not current_amount.is_finite()
        or not outstanding_amount.is_finite()
        or current_amount < 0
        or outstanding_amount < 0
    ):
        raise ValueError("Invalid bill amount returned by provider.")

    return current_amount, outstanding_amount


# ============================================
# HELPER: PARSE PROVIDER DATE
# ============================================

def parse_provider_datetime(value):
    """
    Convert a provider ISO datetime string to a Python datetime.
    """

    if not value:
        return None

    if isinstance(value, datetime):
        return value

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

    except ValueError:
        raise ValueError("Invalid date returned by BBPS provider.")


def parse_provider_date(value):
    """
    Convert a provider date string to a Python date.
    """

    if not value:
        return None

    if hasattr(value, "year") and not isinstance(value, str):
        return value

    try:
        return datetime.strptime(
            str(value),
            "%Y-%m-%d"
        ).date()

    except ValueError:
        raise ValueError("Invalid bill date returned by provider.")


# ============================================
# POST: FETCH CURRENT ELECTRICITY BILL
# ============================================

@router.post(
    "/fetch",
    summary="Fetch current electricity bill",
    status_code=status.HTTP_200_OK
)
def fetch_current_bill(
    request: BillFetchRequest,
    db: Session = Depends(get_db)
):
    """
    Fetch the current outstanding electricity bill.

    Endpoint:
        POST /api/bills/fetch

    This endpoint requires an authorised BBPS integration.

    It must not return estimated or fabricated bill amounts.
    """

    # 1. Validate request
    state_code, discom_code, consumer_number = (
        validate_consumer_request(request)
    )

    # 2. Validate state
    state = (
        db.query(State)
        .filter(
            State.code == state_code,
            State.active.is_(True)
        )
        .first()
    )

    if not state:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Selected state or Union Territory was not found."
        )

    # 3. Validate DISCOM
    discom = (
        db.query(Discom)
        .filter(
            Discom.code == discom_code,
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

    # 4. Verify BBPS integration status
    if discom.integration_status != "ACTIVE":
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Live bill fetching is not currently available "
                "for this electricity provider."
            )
        )

    # 5. Call the BBPS service
    try:
        from services.bbps_service import fetch_current_bill as bbps_fetch

        provider_bill = bbps_fetch(
            discom=discom,
            consumer_number=consumer_number,
            mobile_number=getattr(
                request, "mobile_number", None
            ),
            email=getattr(
                request, "email", None
            )
        )

    except ImportError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="BBPS service has not been configured."
        )

    except TimeoutError:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="The electricity provider did not respond in time."
        )

    except HTTPException:
        raise

    except Exception:
        # Log the detailed exception securely in production.
        # Never expose provider credentials or raw responses.
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to fetch the current bill from the provider."
        )

    # 6. Handle provider's no-bill response
    if provider_bill is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No current bill was returned by the provider."
        )

    if not isinstance(provider_bill, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Invalid response from the electricity provider."
        )

    if provider_bill.get("status") == "NO_BILL":
        return {
            "status": "success",
            "message": "No current outstanding bill was reported.",
            "bill": None
        }

    if provider_bill.get("status") not in {None, "SUCCESS"}:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The electricity provider could not confirm the bill."
        )

    # 7. Validate provider amounts and consumer number
    try:
        current_amount, outstanding_amount = (
            validate_provider_bill(provider_bill)
        )

        returned_consumer_number = str(
            provider_bill["consumer_number"]
        ).strip()

        if returned_consumer_number != consumer_number:
            raise ValueError(
                "Consumer number returned by provider does not match."
            )

        bill_date = parse_provider_date(
            provider_bill.get("bill_date")
        )

        due_date = parse_provider_date(
            provider_bill.get("due_date")
        )

        expires_at = parse_provider_datetime(
            provider_bill.get("expires_at")
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc)
        )

    # 8. Save current bill securely
    # Raw provider response is deliberately not stored here.
    # Store only the fields required for payment and reconciliation.

    now = datetime.now(timezone.utc)

    bill = Bill(
        state_id=state.id,
        discom_id=discom.id,
        consumer_number=consumer_number,
        consumer_name=provider_bill.get("consumer_name"),
        bill_reference=provider_bill.get("bill_reference"),
        billing_period=provider_bill.get("billing_period"),
        bill_date=bill_date,
        due_date=due_date,
        current_bill_amount=current_amount,
        outstanding_amount=outstanding_amount,
        bill_status="FETCHED",
        provider_reference=provider_bill.get("provider_reference"),
        fetched_at=now,
        expires_at=expires_at
    )

    try:
        db.add(bill)
        db.commit()
        db.refresh(bill)

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the fetched bill."
        )

    # 9. Return current bill only
    return {
        "status": "success",
        "message": "Current electricity bill fetched successfully.",
        "bill": {
            "bill_id": bill.id,
            "consumer_name": bill.consumer_name,
            "consumer_number": bill.consumer_number,
            "provider": discom.name,
            "state": state.name,
            "bill_reference": bill.bill_reference,
            "billing_period": bill.billing_period,
            "bill_date": bill.bill_date,
            "due_date": bill.due_date,
            "current_bill_amount": str(bill.current_bill_amount),
            "outstanding_amount": str(bill.outstanding_amount),
            "bill_status": bill.bill_status,
            "fetched_at": bill.fetched_at,
            "expires_at": bill.expires_at
        }
    }


# ============================================
# GET: BILL SERVICE STATUS
# ============================================

@router.get(
    "/status",
    summary="Check bill fetching service status"
)
def bill_service_status():
    """
    Check whether the bill API is responding.

    This does not confirm live BBPS connectivity.
    """

    return {
        "success": True,
        "service": "PowerBill India Bill Fetching",
        "status": "operational",
        "live_bbps_connected": False,
        "historical_bill_display": False,
        "message": (
            "Live BBPS connectivity must be verified "
            "through an authorised provider integration."
        )
    }
