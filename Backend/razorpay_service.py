
"""
PowerBill India - Razorpay Payment Gateway Service

Responsibilities:
    1. Initialise Razorpay client.
    2. Create payment orders.
    3. Convert INR to paise.
    4. Verify checkout signatures.
    5. Verify captured payments directly with Razorpay.
    6. Verify webhook signatures.
    7. Initiate refunds.

SECURITY:
    - Never expose Razorpay secret keys to the frontend.
    - Never trust payment amounts received from the frontend.
    - Verify payment signatures on the backend.
    - Verify payment capture status with Razorpay.
    - Never mark an electricity bill as paid based only on Razorpay success.
"""

import os
import hmac
import hashlib
import logging

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Optional, Any

import razorpay

from dotenv import load_dotenv


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

load_dotenv()

logger = logging.getLogger("powerbill.razorpay")

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "").strip()
RAZORPAY_KEY_SECRET = os.getenv(
    "RAZORPAY_KEY_SECRET", ""
).strip()

RAZORPAY_WEBHOOK_SECRET = os.getenv(
    "RAZORPAY_WEBHOOK_SECRET", ""
).strip()

RAZORPAY_ENVIRONMENT = os.getenv(
    "RAZORPAY_ENVIRONMENT", "test"
).strip().lower()

CURRENCY = "INR"

PAISE_MULTIPLIER = Decimal("100")
MONEY_PRECISION = Decimal("0.01")


# ---------------------------------------------------------
# CUSTOM EXCEPTIONS
# ---------------------------------------------------------

class RazorpayServiceError(Exception):
    """Base Razorpay service exception."""


class RazorpayConfigurationError(RazorpayServiceError):
    """Razorpay credentials are missing or invalid."""


class RazorpayValidationError(RazorpayServiceError):
    """Invalid payment information."""


class RazorpaySignatureError(RazorpayServiceError):
    """Payment or webhook signature verification failed."""


class RazorpayGatewayError(RazorpayServiceError):
    """Razorpay API operation failed."""


# ---------------------------------------------------------
# RAZORPAY CLIENT
# ---------------------------------------------------------

def get_razorpay_client() -> razorpay.Client:
    """
    Initialise and return Razorpay client.

    Credentials are read from environment variables.
    """

    if not RAZORPAY_KEY_ID:
        raise RazorpayConfigurationError(
            "RAZORPAY_KEY_ID is not configured."
        )

    if not RAZORPAY_KEY_SECRET:
        raise RazorpayConfigurationError(
            "RAZORPAY_KEY_SECRET is not configured."
        )

    try:
        return razorpay.Client(
            auth=(
                RAZORPAY_KEY_ID,
                RAZORPAY_KEY_SECRET
            )
        )

    except Exception as exc:
        logger.exception("Razorpay client initialisation failed.")

        raise RazorpayConfigurationError(
            "Unable to initialise Razorpay client."
        ) from exc


# ---------------------------------------------------------
# AMOUNT CONVERSION
# ---------------------------------------------------------

def amount_to_paise(amount: Any) -> int:
    """
    Convert Indian Rupees into paise.

    Example:
        Rs. 100.00 -> 10000 paise
        Rs. 125.50 -> 12550 paise
    """

    try:
        rupees = Decimal(str(amount))

    except (InvalidOperation, TypeError, ValueError) as exc:
        raise RazorpayValidationError(
            "Invalid payment amount."
        ) from exc

    if not rupees.is_finite() or rupees <= Decimal("0"):
        raise RazorpayValidationError(
            "Payment amount must be greater than zero."
        )

    rounded = rupees.quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP
    )

    # Do not silently round an invalid sub-paise amount.
    if rounded != rupees:
        raise RazorpayValidationError(
            "Payment amount cannot contain fractions of a paise."
        )

    return int(rounded * PAISE_MULTIPLIER)


def paise_to_rupees(amount: Any) -> Decimal:
    """Convert paise into Indian Rupees."""

    try:
        paise = Decimal(str(amount))

    except (InvalidOperation, TypeError, ValueError) as exc:
        raise RazorpayValidationError(
            "Invalid paise amount."
        ) from exc

    if not paise.is_finite() or paise < 0:
        raise RazorpayValidationError(
            "Invalid paise amount."
        )

    return (
        paise / PAISE_MULTIPLIER
    ).quantize(MONEY_PRECISION)


# ---------------------------------------------------------
# ORDER CREATION
# ---------------------------------------------------------

def create_payment_order(
    amount: Any,
    receipt: str,
    notes: Optional[dict] = None
) -> dict:
    """
    Create a Razorpay payment order.

    IMPORTANT:
        The amount must come from the backend database,
        not directly from the consumer's browser.

    Returns:
        Razorpay order details.
    """

    client = get_razorpay_client()

    amount_in_paise = amount_to_paise(amount)

    if not receipt or not isinstance(receipt, str):
        raise RazorpayValidationError(
            "A valid receipt reference is required."
        )

    if len(receipt) > 40:
        raise RazorpayValidationError(
            "Receipt reference must not exceed 40 characters."
        )

    order_data = {
        "amount": amount_in_paise,
        "currency": CURRENCY,
        "receipt": receipt,
        "notes": notes or {}
    }

    try:
        response = client.order.create(
            data=order_data
        )

        if not isinstance(response, dict):
            raise RazorpayGatewayError(
                "Invalid order response from Razorpay."
            )

        order_id = response.get("id")

        if not order_id:
            raise RazorpayGatewayError(
                "Razorpay did not return an order ID."
            )

        if int(response.get("amount", -1)) != amount_in_paise:
            raise RazorpayGatewayError(
                "Razorpay order amount does not match."
            )

        if response.get("currency") != CURRENCY:
            raise RazorpayGatewayError(
                "Unexpected currency returned by Razorpay."
            )

        logger.info(
            "Razorpay order created successfully: %s",
            order_id
        )

        return {
            "order_id": order_id,
            "amount": amount_in_paise,
            "amount_in_rupees": str(
                paise_to_rupees(amount_in_paise)
            ),
            "currency": CURRENCY,
            "status": response.get("status"),
            "receipt": receipt,
            "key_id": RAZORPAY_KEY_ID
        }

    except RazorpayServiceError:
        raise

    except Exception as exc:
        logger.exception("Razorpay order creation failed.")

        raise RazorpayGatewayError(
            "Unable to create Razorpay payment order."
        ) from exc


# ---------------------------------------------------------
# CHECKOUT SIGNATURE VERIFICATION
# ---------------------------------------------------------

def verify_checkout_signature(
    order_id: str,
    payment_id: str,
    signature: str
) -> bool:
    """
    Verify Razorpay Checkout payment signature.

    Uses Razorpay's official SDK utility.
    """

    if not all([order_id, payment_id, signature]):
        raise RazorpaySignatureError(
            "Required payment verification fields are missing."
        )

    client = get_razorpay_client()

    payload = {
        "razorpay_order_id": order_id,
        "razorpay_payment_id": payment_id,
        "razorpay_signature": signature
    }

    try:
        client.utility.verify_payment_signature(
            payload
        )

        return True

    except Exception as exc:
        logger.warning(
            "Razorpay checkout signature verification failed."
        )

        raise RazorpaySignatureError(
            "Payment signature verification failed."
        ) from exc


# ---------------------------------------------------------
# FETCH PAYMENT FROM RAZORPAY
# ---------------------------------------------------------

def fetch_payment(payment_id: str) -> dict:
    """Retrieve payment details directly from Razorpay."""

    if not payment_id:
        raise RazorpayValidationError(
            "Razorpay payment ID is required."
        )

    client = get_razorpay_client()

    try:
        response = client.payment.fetch(
            payment_id
        )

        if not isinstance(response, dict):
            raise RazorpayGatewayError(
                "Invalid payment response from Razorpay."
            )

        return response

    except RazorpayServiceError:
        raise

    except Exception as exc:
        logger.exception("Razorpay payment fetch failed.")

        raise RazorpayGatewayError(
            "Unable to retrieve payment details."
        ) from exc


# ---------------------------------------------------------
# VERIFY PAYMENT CAPTURE
# ---------------------------------------------------------

def verify_captured_payment(
    order_id: str,
    payment_id: str,
    expected_amount: Any
) -> dict:
    """
    Verify that Razorpay has captured the expected payment.

    Validates:
        - Razorpay order ID
        - Payment ID
        - Captured payment status
        - Amount
        - Currency

    This function does not mark the electricity bill as PAID.
    BBPS must separately confirm bill-payment success.
    """

    expected_paise = amount_to_paise(
        expected_amount
    )

    payment = fetch_payment(
        payment_id
    )

    actual_order_id = payment.get("order_id")

    actual_amount = payment.get("amount")
    actual_currency = payment.get("currency")
    actual_status = payment.get("status")

    if actual_order_id != order_id:
        raise RazorpayValidationError(
            "Payment order ID does not match."
        )

    if actual_status != "captured":
        raise RazorpayValidationError(
            "Razorpay payment has not been captured."
        )

    try:
        actual_paise = int(actual_amount)

    except (TypeError, ValueError) as exc:
        raise RazorpayValidationError(
            "Invalid payment amount returned by Razorpay."
        ) from exc

    if actual_paise != expected_paise:
        raise RazorpayValidationError(
            "Captured payment amount does not match the bill."
        )

    if actual_currency != CURRENCY:
        raise RazorpayValidationError(
            "Payment currency does not match INR."
        )

    return {
        "verified": True,
        "payment_id": payment_id,
        "order_id": order_id,
        "amount": str(
            paise_to_rupees(actual_paise)
        ),
        "amount_in_paise": actual_paise,
        "currency": actual_currency,
        "payment_status": "SUCCESS",
        "captured": True
    }


# ---------------------------------------------------------
# WEBHOOK SIGNATURE VERIFICATION
# ---------------------------------------------------------

def verify_webhook_signature(
    raw_body: bytes,
    signature: str
) -> bool:
    """
    Verify Razorpay webhook signature.

    IMPORTANT:
        Pass the exact raw HTTP request body.
        Do not parse and re-serialize JSON before verification.
    """

    if not RAZORPAY_WEBHOOK_SECRET:
        raise RazorpayConfigurationError(
            "RAZORPAY_WEBHOOK_SECRET is not configured."
        )

    if not raw_body or not signature:
        raise RazorpaySignatureError(
            "Webhook body or signature is missing."
        )

    try:
        expected_signature = hmac.new(
            RAZORPAY_WEBHOOK_SECRET.encode("utf-8"),
            raw_body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(
            expected_signature,
            signature
        ):
            raise RazorpaySignatureError(
                "Invalid Razorpay webhook signature."
            )

        return True

    except RazorpaySignatureError:
        raise

    except Exception as exc:
        logger.exception("Webhook signature verification error.")

        raise RazorpaySignatureError(
            "Unable to verify Razorpay webhook."
        ) from exc


# ---------------------------------------------------------
# REFUND INITIATION
# ---------------------------------------------------------

def create_refund(
    payment_id: str,
    amount: Optional[Any] = None,
    notes: Optional[dict] = None
) -> dict:
    """
    Initiate a Razorpay refund.

    If amount is omitted, Razorpay is asked to refund
    the full captured payment.

    IMPORTANT:
        Refund initiation does not mean the refund is complete.
        Track the refund status separately.
    """

    if not payment_id:
        raise RazorpayValidationError(
            "Payment ID is required for refund."
        )

    client = get_razorpay_client()

    refund_data = {}

    if amount is not None:
        refund_data["amount"] = amount_to_paise(
            amount
        )

    if notes:
        refund_data["notes"] = notes

    try:
        response = client.payment.refund(
            payment_id,
            refund_data
        )

        if not isinstance(response, dict):
            raise RazorpayGatewayError(
                "Invalid refund response from Razorpay."
            )

        return {
            "refund_id": response.get("id"),
            "payment_id": payment_id,
            "amount": response.get("amount"),
            "currency": response.get("currency"),
            "status": response.get("status"),
            "created_at": response.get("created_at")
        }

    except RazorpayServiceError:
        raise

    except Exception as exc:
        logger.exception("Razorpay refund initiation failed.")

        raise RazorpayGatewayError(
            "Unable to initiate Razorpay refund."
        ) from exc


# ---------------------------------------------------------
# PAYMENT STATUS NORMALIZATION
# ---------------------------------------------------------

def normalize_payment_status(
    razorpay_status: Optional[str]
) -> str:
    """Convert Razorpay payment status to PowerBill status."""

    status = str(
        razorpay_status or ""
    ).strip().lower()

    mapping = {
        "created": "CREATED",
        "authorized": "AUTHORIZED",
        "captured": "SUCCESS",
        "refunded": "REFUNDED",
        "failed": "FAILED"
    }

    return mapping.get(
        status,
        "UNKNOWN"
    )


# ---------------------------------------------------------
# ENVIRONMENT STATUS
# ---------------------------------------------------------

def get_gateway_status() -> dict:
    """
    Return safe gateway configuration status.

    Does not return secret keys.
    """

    credentials_configured = bool(
        RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET
    )

    webhook_configured = bool(
        RAZORPAY_WEBHOOK_SECRET
    )

    return {
        "gateway": "RAZORPAY",
        "environment": RAZORPAY_ENVIRONMENT,
        "credentials_configured": credentials_configured,
        "webhook_configured": webhook_configured,
        "currency": CURRENCY,
        "integration_ready": (
            credentials_configured
            and webhook_configured
        )
    }
