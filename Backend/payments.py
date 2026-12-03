
"""
PowerBill India
File: backend/routers/payments.py

Purpose:
    - Create Razorpay payment orders.
    - Verify Razorpay payment signatures.
    - Initiate electricity bill payment through BBPS.
    - Track gateway and bill-payment statuses separately.
    - Generate payment receipts after confirmed bill payment.
    - Process Razorpay webhooks.

Security:
    - Never trust the amount supplied by the frontend.
    - Always retrieve the outstanding amount from PostgreSQL.
    - Verify Razorpay signatures on the backend.
    - Never mark a bill paid based only on a gateway success.
"""

import os
import json
import hmac
import hashlib
import logging

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

import razorpay

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Header,
    status
)

from sqlalchemy.orm import Session

from database import get_db
from models import Bill, Payment, PaymentReceipt
from schemas import (
    PaymentOrderRequest,
    PaymentVerificationRequest
)


# ============================================
# ROUTER CONFIGURATION
# ============================================

router = APIRouter(
    prefix="/api/payments",
    tags=["Razorpay Payments"]
)

logger = logging.getLogger(__name__)


# ============================================
# RAZORPAY CONFIGURATION
# ============================================

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = os.getenv("RAZORPAY_WEBHOOK_SECRET")

CURRENCY = "INR"


def get_razorpay_client():
    """
    Return an authenticated Razorpay client.
    """

    if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay has not been configured."
        )

    return razorpay.Client(
        auth=(
            RAZORPAY_KEY_ID,
            RAZORPAY_KEY_SECRET
        )
    )


# ============================================
# HELPER: CONVERT RUPEES TO PAISE
# ============================================

def amount_to_paise(amount: Decimal) -> int:
    """
    Razorpay accepts payment amounts in the smallest
    currency unit. For INR, that is paise.
    """

    if not amount.is_finite() or amount <= Decimal("0"):
        raise ValueError("Payment amount must be greater than zero.")

    paise = (
        amount * Decimal("100")
    ).quantize(
        Decimal("1"),
        rounding=ROUND_HALF_UP
    )

    return int(paise)


# ============================================
# HELPER: FIND CURRENT BILL
# ============================================

def get_payable_bill(
    db: Session,
    bill_id: int
):
    """
    Retrieve a bill that can be paid.

    This implementation deliberately does not accept
    a payment amount from the frontend.
    """

    bill = (
        db.query(Bill)
        .filter(Bill.id == bill_id)
        .with_for_update()
        .first()
    )

    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Electricity bill not found."
        )

    if bill.bill_status in {"PAID", "EXPIRED", "FAILED"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This bill is not available for payment."
        )

    if bill.expires_at:
        expiry = bill.expires_at

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        if expiry <= datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This bill has expired. Fetch the current bill again."
            )

    amount = Decimal(str(bill.outstanding_amount))

    if not amount.is_finite() or amount <= Decimal("0"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="There is no payable outstanding amount."
        )

    return bill, amount


# ============================================
# HELPER: VERIFY RAZORPAY SIGNATURE
# ============================================

def verify_checkout_signature(
    client,
    order_id: str,
    payment_id: str,
    signature: str
):
    """
    Verify Razorpay Checkout payment signature.
    """

    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature
        })

        return True

    except razorpay.errors.SignatureVerificationError:
        return False


# ============================================
# HELPER: CREATE PAYMENT RECEIPT
# ============================================

def create_payment_receipt(
    db: Session,
    payment: Payment,
    bill: Bill
):
    """
    Generate a receipt only after both payment and
    electricity bill payment are confirmed.
    """

    existing_receipt = (
        db.query(PaymentReceipt)
        .filter(
            PaymentReceipt.payment_id == payment.id
        )
        .first()
    )

    if existing_receipt:
        return existing_receipt

    receipt = PaymentReceipt(
        payment_id=payment.id,
        receipt_number=f"PBI-{uuid4().hex[:12].upper()}",
        consumer_name=bill.consumer_name,
        consumer_number=bill.consumer_number,
        discom=bill.discom.name if bill.discom else None,
        amount=payment.amount,
        currency=payment.currency,
        status="GENERATED",
        issued_at=datetime.now(timezone.utc)
    )

    db.add(receipt)

    return receipt


# ============================================
# HELPER: INITIATE BBPS BILL PAYMENT
# ============================================

def initiate_provider_payment(
    bill: Bill,
    payment: Payment
):
    """
    Send the payment request to the authorised BBPS provider.

    Implement this function in services/bbps_service.py.

    Expected normalized response:

    {
        "status": "SUCCESS",
        "provider_transaction_id": "PROVIDER-123",
        "message": "Bill payment successful"
    }

    A Razorpay success is NOT a BBPS bill-payment success.
    """

    try:
        from services.bbps_service import pay_current_bill

        return pay_current_bill(
            bill=bill,
            payment=payment,
            idempotency_key=f"POWERBILL-PAYMENT-{payment.id}"
        )

    except (ImportError, AttributeError, NotImplementedError):
        logger.warning(
            "BBPS payment service is not configured for payment %s",
            payment.id
        )

        return {
            "status": "UNKNOWN",
            "message": "BBPS payment service is not configured."
        }


# ============================================
# POST: CREATE RAZORPAY ORDER
# ============================================

@router.post(
    "/create-order",
    summary="Create Razorpay payment order",
    status_code=status.HTTP_201_CREATED
)
def create_payment_order(
    request: PaymentOrderRequest,
    db: Session = Depends(get_db)
):
    """
    Create a Razorpay order using the saved current bill.

    Endpoint:
        POST /api/payments/create-order

    The amount is always obtained from PostgreSQL.
    Any amount supplied by the frontend is ignored.
    """

    client = get_razorpay_client()

    # Begin transaction and lock the bill row.
    try:
        bill, payable_amount = get_payable_bill(
            db=db,
            bill_id=request.bill_id
        )

        # Prevent creating multiple active orders for the same bill.
        existing_payment = (
            db.query(Payment)
            .filter(
                Payment.bill_id == bill.id,
                Payment.payment_status.in_(
                    ["CREATED", "PENDING"]
                )
            )
            .order_by(Payment.created_at.desc())
            .first()
        )

        if existing_payment:
            if existing_payment.gateway_order_id:
                db.rollback()

                return {
                    "success": True,
                    "message": "An active payment order already exists.",
                    "payment_id": existing_payment.id,
                    "razorpay_key_id": RAZORPAY_KEY_ID,
                    "razorpay_order_id": (
                        existing_payment.gateway_order_id
                    ),
                    "amount": amount_to_paise(payable_amount),
                    "currency": existing_payment.currency
                }

        amount_in_paise = amount_to_paise(payable_amount)

        receipt_reference = (
            f"PBI-{bill.id}-{uuid4().hex[:8].upper()}"
        )

        razorpay_order = client.order.create({
            "amount": amount_in_paise,
            "currency": CURRENCY,
            "receipt": receipt_reference,
            "notes": {
                "bill_id": str(bill.id),
                "consumer_number": bill.consumer_number,
                "discom_id": str(bill.discom_id)
            }
        })

        payment = Payment(
            bill_id=bill.id,
            user_id=bill.user_id,
            gateway="RAZORPAY",
            gateway_order_id=razorpay_order["id"],
            amount=payable_amount,
            currency=CURRENCY,
            payment_status="CREATED",
            bill_payment_status="NOT_INITIATED"
        )

        db.add(payment)
        db.flush()

        db.commit()
        db.refresh(payment)

        return {
            "success": True,
            "message": "Razorpay payment order created.",
            "payment_id": payment.id,
            "razorpay_key_id": RAZORPAY_KEY_ID,
            "razorpay_order_id": payment.gateway_order_id,
            "amount": amount_in_paise,
            "currency": CURRENCY
        }

    except HTTPException:
        db.rollback()
        raise

    except razorpay.errors.RazorpayError:
        db.rollback()

        logger.exception("Razorpay order creation failed")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to create Razorpay payment order."
        )

    except Exception:
        db.rollback()

        logger.exception("Payment order creation failed")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create payment order."
        )


# ============================================
# POST: VERIFY PAYMENT AND INITIATE BBPS
# ============================================

@router.post(
    "/verify",
    summary="Verify Razorpay payment and process bill payment"
)
def verify_payment(
    request: PaymentVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Verify Razorpay Checkout signature and initiate
    electricity bill payment through the BBPS provider.

    Endpoint:
        POST /api/payments/verify

    Receipt generation requires confirmed BBPS success.
    """

    client = get_razorpay_client()

    payment = (
        db.query(Payment)
        .filter(
            Payment.gateway_order_id == request.razorpay_order_id
        )
        .with_for_update()
        .first()
    )

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment order not found."
        )

    if payment.payment_status == "SUCCESS":
        if payment.bill_payment_status == "SUCCESS":
            receipt = (
                db.query(PaymentReceipt)
                .filter(
                    PaymentReceipt.payment_id == payment.id
                )
                .first()
            )

            return {
                "success": True,
                "payment_status": "SUCCESS",
                "bill_payment_status": "SUCCESS",
                "receipt_number": (
                    receipt.receipt_number if receipt else None
                ),
                "message": "Bill payment has already been confirmed."
            }

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Payment is already captured. "
                "Check the bill-payment status before retrying."
            )
        )

    if payment.payment_status in {"FAILED", "REFUNDED"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This payment cannot be verified again."
        )

    if payment.gateway_order_id != request.razorpay_order_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment order mismatch."
        )

    # Verify Checkout signature.
    signature_valid = verify_checkout_signature(
        client=client,
        order_id=request.razorpay_order_id,
        payment_id=request.razorpay_payment_id,
        signature=request.razorpay_signature
    )

    if not signature_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid Razorpay payment signature."
        )

    # Verify payment directly with Razorpay.
    try:
        gateway_payment = client.payment.fetch(
            request.razorpay_payment_id
        )

    except razorpay.errors.RazorpayError:
        logger.exception("Unable to retrieve Razorpay payment")

        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Unable to confirm payment with Razorpay."
        )

    if gateway_payment.get("order_id") != payment.gateway_order_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Razorpay payment order does not match."
        )

    if gateway_payment.get("status") != "captured":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Razorpay payment has not been captured."
        )

    expected_paise = amount_to_paise(
        Decimal(str(payment.amount))
    )

    if int(gateway_payment.get("amount", -1)) != expected_paise:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment amount does not match the saved bill."
        )

    if gateway_payment.get("currency") != payment.currency:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Payment currency mismatch."
        )

    # Persist gateway success before calling BBPS.
    # This allows reconciliation if the BBPS request fails.
    bill = (
        db.query(Bill)
        .filter(Bill.id == payment.bill_id)
        .first()
    )

    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Associated electricity bill not found."
        )

    payment.gateway_payment_id = request.razorpay_payment_id
    payment.payment_status = "SUCCESS"
    payment.paid_at = datetime.now(timezone.utc)

    # Do not store the raw signature after verification.
    payment.gateway_signature = None

    payment.gateway_response = {
        "payment_id": request.razorpay_payment_id,
        "order_id": request.razorpay_order_id,
        "status": "captured",
        "verified": True
    }

    payment.bill_payment_status = "PENDING"
    payment.failure_reason = None

    try:
        db.commit()
        db.refresh(payment)

    except Exception:
        db.rollback()
        logger.exception("Unable to save payment verification")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save payment verification."
        )

    # Initiate the electricity bill payment.
    # This operation must be idempotent in the BBPS service.
    try:
        provider_result = initiate_provider_payment(
            bill=bill,
            payment=payment
        )

    except Exception:
        logger.exception(
            "BBPS payment initiation failed for payment %s",
            payment.id
        )

        return {
            "success": False,
            "payment_status": "SUCCESS",
            "bill_payment_status": "UNKNOWN",
            "message": (
                "Razorpay payment was captured, but electricity "
                "bill payment could not be confirmed. "
                "Do not pay again. The transaction requires reconciliation."
            ),
            "payment_id": payment.id
        }

    provider_status = (
        provider_result.get("status", "UNKNOWN")
        if isinstance(provider_result, dict)
        else "UNKNOWN"
    )

    if provider_status == "SUCCESS":
        payment.bill_payment_status = "SUCCESS"
        payment.transaction_reference = provider_result.get(
            "provider_transaction_id"
        )

        bill.bill_status = "PAID"

        receipt = create_payment_receipt(
            db=db,
            payment=payment,
            bill=bill
        )

        try:
            db.commit()
            db.refresh(receipt)

        except Exception:
            db.rollback()

            logger.exception(
                "Receipt persistence failed for payment %s",
                payment.id
            )

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=(
                    "Bill payment was confirmed, but receipt "
                    "generation requires reconciliation."
                )
            )

        return {
            "success": True,
            "payment_status": "SUCCESS",
            "bill_payment_status": "SUCCESS",
            "message": "Electricity bill payment confirmed.",
            "payment_id": payment.id,
            "receipt_number": receipt.receipt_number,
            "amount": str(payment.amount),
            "currency": payment.currency
        }

    if provider_status == "FAILED":
        payment.bill_payment_status = "FAILED"
        payment.failure_reason = provider_result.get(
            "message",
            "BBPS provider reported payment failure."
        )

        db.commit()

        return {
            "success": False,
            "payment_status": "SUCCESS",
            "bill_payment_status": "FAILED",
            "message": (
                "Razorpay payment was captured, but the electricity "
                "bill payment failed. A refund or reconciliation "
                "process is required. Do not retry the payment."
            ),
            "payment_id": payment.id
        }

    # PENDING / UNKNOWN must not produce a receipt.
    payment.bill_payment_status = "UNKNOWN"
    db.commit()

    return {
        "success": False,
        "payment_status": "SUCCESS",
        "bill_payment_status": "UNKNOWN",
        "message": (
            "Razorpay payment was captured. Electricity bill payment "
            "is awaiting provider confirmation."
        ),
        "payment_id": payment.id
    }


# ============================================
# POST: RAZORPAY WEBHOOK
# ============================================

@router.post(
    "/webhook",
    summary="Receive Razorpay payment webhook"
)
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(
        default=None,
        alias="X-Razorpay-Signature"
    ),
    db: Session = Depends(get_db)
):
    """
    Receive and verify Razorpay webhook events.

    Webhook signature is calculated using the raw request body.
    Only verified events can update payment records.
    """

    if not RAZORPAY_WEBHOOK_SECRET:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Razorpay webhook is not configured."
        )

    if not x_razorpay_signature:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Razorpay webhook signature."
        )

    raw_body = await request.body()

    expected_signature = hmac.new(
        RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        x_razorpay_signature
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook signature."
        )

    try:
        event_data = json.loads(raw_body)
    except json.JSONDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid webhook JSON."
        )

    event_name = event_data.get("event")

    payload = event_data.get("payload", {})
    payment_entity = (
        payload.get("payment", {})
        .get("entity", {})
    )

    order_id = payment_entity.get("order_id")
    payment_id = payment_entity.get("id")

    if not order_id:
        return {
            "success": True,
            "message": "Webhook received; no matching order identifier."
        }

    payment = (
        db.query(Payment)
        .filter(Payment.gateway_order_id == order_id)
        .with_for_update()
        .first()
    )

    if not payment:
        logger.warning(
            "Received Razorpay webhook for unknown order %s",
            order_id
        )

        return {
            "success": True,
            "message": "Webhook received; payment record not found."
        }

    # Handle payment captured event.
    if event_name == "payment.captured":
        if payment.payment_status != "SUCCESS":
            expected_paise = amount_to_paise(
                Decimal(str(payment.amount))
            )

            if (
                payment_id
                and payment_entity.get("amount") == expected_paise
                and payment_entity.get("currency") == payment.currency
            ):
                payment.gateway_payment_id = payment_id
                payment.payment_status = "SUCCESS"
                payment.bill_payment_status = "PENDING"
                payment.paid_at = datetime.now(timezone.utc)

                payment.gateway_response = {
                    "payment_id": payment_id,
                    "order_id": order_id,
                    "status": "captured",
                    "source": "verified_webhook"
                }

                db.commit()

    # Handle payment failure event.
    elif event_name == "payment.failed":
        if payment.payment_status not in {"SUCCESS", "REFUNDED"}:
            payment.payment_status = "FAILED"
            payment.bill_payment_status = "NOT_INITIATED"

            payment.failure_reason = payment_entity.get(
                "error_description",
                "Razorpay payment failed."
            )

            db.commit()

    # Do not mark the electricity bill as paid here.
    # BBPS confirmation is a separate operation.

    return {
        "success": True,
        "message": "Razorpay webhook processed.",
        "event": event_name
    }


# ============================================
# GET: PAYMENT STATUS
# ============================================

@router.get(
    "/{payment_id}/status",
    summary="Get current payment status"
)
def get_payment_status(
    payment_id: int,
    db: Session = Depends(get_db)
):
    """
    Return current gateway and electricity bill-payment status.

    Consumer authentication and ownership checks must be added
    before exposing this endpoint publicly.
    """

    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .first()
    )

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment record not found."
        )

    return {
        "success": True,
        "payment_id": payment.id,
        "payment_status": payment.payment_status,
        "bill_payment_status": payment.bill_payment_status,
        "amount": str(payment.amount),
        "currency": payment.currency,
        "transaction_reference": payment.transaction_reference,
        "paid_at": payment.paid_at
    }


# ============================================
# GET: PAYMENT RECEIPT
# ============================================

@router.get(
    "/{payment_id}/receipt",
    summary="Get confirmed electricity payment receipt"
)
def get_payment_receipt(
    payment_id: int,
    db: Session = Depends(get_db)
):
    """
    Return a receipt only when both Razorpay and BBPS
    have confirmed the transaction.
    """

    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .first()
    )

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment record not found."
        )

    if (
        payment.payment_status != "SUCCESS"
        or payment.bill_payment_status != "SUCCESS"
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A confirmed bill-payment receipt is not available."
        )

    receipt = (
        db.query(PaymentReceipt)
        .filter(PaymentReceipt.payment_id == payment.id)
        .first()
    )

    if not receipt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payment receipt not found."
        )

    return {
        "success": True,
        "receipt": {
            "receipt_number": receipt.receipt_number,
            "consumer_name": receipt.consumer_name,
            "consumer_number": receipt.consumer_number,
            "discom": receipt.discom,
            "amount": str(receipt.amount),
            "currency": receipt.currency,
            "status": receipt.status,
            "issued_at": receipt.issued_at,
            "transaction_reference": payment.transaction_reference
        }
    }
