
"""
PowerBill India - BBPS Integration Service

Responsibilities:
    - Fetch current electricity bills.
    - Pay electricity bills.
    - Check provider payment status.
    - Normalize provider responses.
    - Handle timeouts and integration failures.

IMPORTANT:
    BBPS provider APIs differ. This module provides a normalized
    integration contract. Implement the provider-specific adapter
    using the official documentation supplied by your BBPS partner.

    Never return fake SUCCESS responses.
"""

import os
import logging
from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
from typing import Optional, Any

import httpx
from dotenv import load_dotenv


# ---------------------------------------------------------
# CONFIGURATION
# ---------------------------------------------------------

load_dotenv()

logger = logging.getLogger("powerbill.bbps")

BBPS_PROVIDER = os.getenv("BBPS_PROVIDER", "").strip()
BBPS_API_BASE_URL = os.getenv("BBPS_API_BASE_URL", "").strip()
BBPS_API_KEY = os.getenv("BBPS_API_KEY", "").strip()
BBPS_API_SECRET = os.getenv("BBPS_API_SECRET", "").strip()

BBPS_TIMEOUT = float(os.getenv("BBPS_TIMEOUT_SECONDS", "20"))

SUPPORTED_CURRENCIES = {"INR"}


# ---------------------------------------------------------
# CUSTOM EXCEPTIONS
# ---------------------------------------------------------

class BBPSError(Exception):
    """Base BBPS integration exception."""


class BBPSConfigurationError(BBPSError):
    """Raised when BBPS integration is not configured."""


class BBPSTimeoutError(BBPSError):
    """Raised when the BBPS provider times out."""


class BBPSProviderError(BBPSError):
    """Raised when the BBPS provider returns an error."""


class BBPSValidationError(BBPSError):
    """Raised when provider response validation fails."""


# ---------------------------------------------------------
# GENERAL HELPERS
# ---------------------------------------------------------

def decimal_value(value: Any, field_name: str) -> Decimal:
    """Convert monetary values safely into Decimal."""

    try:
        result = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise BBPSValidationError(
            f"Invalid {field_name} returned by BBPS provider."
        )

    if not result.is_finite():
        raise BBPSValidationError(
            f"Invalid {field_name} returned by BBPS provider."
        )

    return result


def validate_amount(value: Any) -> Decimal:
    """Validate bill amount."""

    amount = decimal_value(value, "bill amount")

    if amount <= Decimal("0"):
        raise BBPSValidationError(
            "Bill amount must be greater than zero."
        )

    return amount.quantize(Decimal("0.01"))


def safe_log(message: str) -> None:
    """Log integration information without exposing credentials."""

    logger.info(message)


def ensure_provider_configured() -> None:
    """Check whether provider integration settings exist."""

    if not BBPS_PROVIDER:
        raise BBPSConfigurationError(
            "BBPS provider is not configured."
        )

    if not BBPS_API_BASE_URL:
        raise BBPSConfigurationError(
            "BBPS API base URL is missing."
        )

    if not BBPS_API_KEY or not BBPS_API_SECRET:
        raise BBPSConfigurationError(
            "BBPS provider credentials are missing."
        )


def normalize_status(status: Any) -> str:
    """Normalize provider transaction status."""

    if not status:
        return "UNKNOWN"

    value = str(status).strip().upper()

    mapping = {
        "SUCCESS": "SUCCESS",
        "SUCCESSFUL": "SUCCESS",
        "COMPLETED": "SUCCESS",
        "PAID": "SUCCESS",

        "PENDING": "PENDING",
        "PROCESSING": "PENDING",
        "IN_PROGRESS": "PENDING",

        "FAILED": "FAILED",
        "FAILURE": "FAILED",
        "REJECTED": "FAILED",

        "UNKNOWN": "UNKNOWN",
        "TIMEOUT": "UNKNOWN"
    }

    return mapping.get(value, "UNKNOWN")


# ---------------------------------------------------------
# DATE HELPERS
# ---------------------------------------------------------

def parse_provider_date(value: Any) -> Optional[str]:
    """Normalize date values to YYYY-MM-DD."""

    if value is None or value == "":
        return None

    if isinstance(value, datetime):
        return value.date().isoformat()

    try:
        return datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        ).date().isoformat()
    except ValueError:
        try:
            return datetime.strptime(
                str(value), "%Y-%m-%d"
            ).date().isoformat()
        except ValueError:
            raise BBPSValidationError(
                "Invalid date returned by BBPS provider."
            )


# ---------------------------------------------------------
# PROVIDER ADAPTER CONTRACT
# ---------------------------------------------------------

class BaseBBPSProvider:
    """
    Provider integration interface.

    Create a subclass for your authorised BBPS partner.

    Implement these methods using that provider's official
    API documentation, authentication and response format.
    """

    def fetch_bill(
        self,
        consumer_number: str,
        discom_code: str,
        mobile_number: Optional[str] = None,
        email: Optional[str] = None
    ) -> dict:

        raise NotImplementedError(
            "Implement fetch_bill() using your BBPS provider API."
        )

    def pay_bill(
        self,
        provider_bill_reference: str,
        amount: Decimal,
        idempotency_key: str
    ) -> dict:

        raise NotImplementedError(
            "Implement pay_bill() using your BBPS provider API."
        )

    def check_payment_status(
        self,
        provider_transaction_reference: str
    ) -> dict:

        raise NotImplementedError(
            "Implement check_payment_status() using your BBPS provider API."
        )


# ---------------------------------------------------------
# ACTIVE PROVIDER
# ---------------------------------------------------------

def get_bbps_provider() -> BaseBBPSProvider:
    """
    Return the configured BBPS provider adapter.

    Replace this function with your provider-specific adapter
    after receiving official API documentation.

    Fail closed when no adapter is configured.
    """

    ensure_provider_configured()

    # Example after creating your provider adapter:
    #
    # from .your_bbps_provider import YourBBPSProvider
    # return YourBBPSProvider()
    #
    # Do not enable an invented generic BBPS API.

    raise BBPSConfigurationError(
        f"Provider '{BBPS_PROVIDER}' credentials exist, but its "
        "API adapter has not been implemented."
    )


# ---------------------------------------------------------
# NORMALIZE CURRENT BILL
# ---------------------------------------------------------

def normalize_bill_response(
    response: dict,
    requested_consumer_number: str
) -> dict:
    """Convert provider response into PowerBill standard format."""

    if not isinstance(response, dict):
        raise BBPSValidationError(
            "Invalid bill response from provider."
        )

    status = normalize_status(response.get("status"))

    if status != "SUCCESS":
        raise BBPSProviderError(
            "BBPS provider could not fetch the current bill."
        )

    consumer_number = str(
        response.get("consumer_number", "")
    ).strip()

    if consumer_number != str(requested_consumer_number).strip():
        raise BBPSValidationError(
            "Provider returned a different consumer number."
        )

    consumer_name = str(
        response.get("consumer_name", "")
    ).strip()

    bill_reference = str(
        response.get("bill_reference", "")
    ).strip()

    if not bill_reference:
        raise BBPSValidationError(
            "Provider bill reference is missing."
        )

    current_amount = validate_amount(
        response.get("current_bill_amount")
    )

    outstanding_amount = validate_amount(
        response.get("outstanding_amount")
    )

    bill_status = str(
        response.get("bill_status", "UNKNOWN")
    ).strip().upper()

    if bill_status not in {
        "UNPAID", "PARTIALLY_PAID", "PAID", "UNKNOWN"
    }:
        bill_status = "UNKNOWN"

    return {
        "status": "SUCCESS",
        "consumer_name": consumer_name,
        "consumer_number": consumer_number,
        "bill_reference": bill_reference,

        "billing_period": response.get("billing_period"),

        "bill_date": parse_provider_date(
            response.get("bill_date")
        ),

        "due_date": parse_provider_date(
            response.get("due_date")
        ),

        "current_bill_amount": str(current_amount),
        "outstanding_amount": str(outstanding_amount),

        "bill_status": bill_status,

        "provider_reference": response.get(
            "provider_reference"
        ),

        "expires_at": response.get("expires_at"),

        "fetched_at": datetime.now(
            timezone.utc
        ).isoformat()
    }


# ---------------------------------------------------------
# FETCH CURRENT ELECTRICITY BILL
# ---------------------------------------------------------

def fetch_current_bill(
    discom: Any,
    consumer_number: str,
    mobile_number: Optional[str] = None,
    email: Optional[str] = None
) -> dict:
    """
    Fetch only the current electricity bill.

    Parameters:
        discom:
            DISCOM database object.

        consumer_number:
            Electricity consumer account number.

        mobile_number:
            Optional registered mobile number.

        email:
            Optional registered email.

    Returns:
        Normalized current bill response.
    """

    if not consumer_number or not consumer_number.strip():
        raise BBPSValidationError(
            "Consumer number is required."
        )

    discom_code = getattr(discom, "code", None)

    if not discom_code:
        raise BBPSValidationError(
            "DISCOM code is missing."
        )

    provider = get_bbps_provider()

    try:
        response = provider.fetch_bill(
            consumer_number=consumer_number.strip(),
            discom_code=discom_code,
            mobile_number=mobile_number,
            email=email
        )

        normalized = normalize_bill_response(
            response=response,
            requested_consumer_number=consumer_number
        )

        safe_log(
            f"Current bill fetched successfully for DISCOM "
            f"{discom_code}."
        )

        return normalized

    except httpx.TimeoutException as exc:
        logger.warning("BBPS bill-fetch request timed out.")
        raise BBPSTimeoutError(
            "Bill provider request timed out. Please retry later."
        ) from exc

    except BBPSError:
        raise

    except Exception as exc:
        logger.exception("Unexpected BBPS bill-fetch error.")
        raise BBPSProviderError(
            "Unable to fetch the current electricity bill."
        ) from exc


# ---------------------------------------------------------
# PAY CURRENT ELECTRICITY BILL
# ---------------------------------------------------------

def pay_current_bill(
    bill: Any,
    amount: Any,
    idempotency_key: str
) -> dict:
    """
    Submit an electricity bill payment to the BBPS provider.

    Call only after Razorpay payment has been captured and
    verified by the backend.

    Never mark the electricity bill as PAID merely because
    the payment gateway reports SUCCESS.
    """

    if not idempotency_key:
        raise BBPSValidationError(
            "Payment idempotency key is required."
        )

    provider_bill_reference = getattr(
        bill, "provider_reference", None
    )

    if not provider_bill_reference:
        raise BBPSValidationError(
            "Provider bill reference is missing."
        )

    payable_amount = validate_amount(amount)

    provider = get_bbps_provider()

    try:
        response = provider.pay_bill(
            provider_bill_reference=provider_bill_reference,
            amount=payable_amount,
            idempotency_key=idempotency_key
        )

        if not isinstance(response, dict):
            raise BBPSValidationError(
                "Invalid payment response from provider."
            )

        status = normalize_status(response.get("status"))

        result = {
            "status": status,
            "provider_transaction_reference": response.get(
                "provider_transaction_reference"
            ),
            "amount": str(payable_amount),
            "currency": "INR",
            "message": str(
                response.get("message", "Payment submitted.")
            )
        }

        if status == "SUCCESS":
            result["message"] = (
                "Provider confirmed electricity bill payment."
            )

        elif status == "PENDING":
            result["message"] = (
                "Payment is being processed. Check provider status."
            )

        elif status == "FAILED":
            result["message"] = (
                "Provider reported that electricity bill payment failed."
            )

        else:
            result["message"] = (
                "Payment status is unknown. Reconciliation is required."
            )

        return result

    except httpx.TimeoutException as exc:
        logger.warning(
            "BBPS payment request timed out. "
            "Do not submit a new payment with a different idempotency key."
        )

        return {
            "status": "UNKNOWN",
            "provider_transaction_reference": None,
            "amount": str(payable_amount),
            "currency": "INR",
            "message": (
                "Provider request timed out. Check transaction status "
                "before retrying."
            )
        }

    except BBPSError:
        raise

    except Exception as exc:
        logger.exception("Unexpected BBPS payment error.")

        return {
            "status": "UNKNOWN",
            "provider_transaction_reference": None,
            "amount": str(payable_amount),
            "currency": "INR",
            "message": (
                "Payment outcome could not be confirmed. "
                "Reconciliation is required."
            )
        }


# ---------------------------------------------------------
# CHECK PAYMENT STATUS
# ---------------------------------------------------------

def check_payment_status(
    provider_transaction_reference: str
) -> dict:
    """Check payment status directly with the BBPS provider."""

    if not provider_transaction_reference:
        raise BBPSValidationError(
            "Provider transaction reference is required."
        )

    provider = get_bbps_provider()

    try:
        response = provider.check_payment_status(
            provider_transaction_reference
        )

        if not isinstance(response, dict):
            raise BBPSValidationError(
                "Invalid payment-status response."
            )

        return {
            "status": normalize_status(
                response.get("status")
            ),
            "provider_transaction_reference": (
                provider_transaction_reference
            ),
            "message": str(
                response.get("message", "")
            ),
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except httpx.TimeoutException as exc:
        raise BBPSTimeoutError(
            "Payment status check timed out."
        ) from exc

    except BBPSError:
        raise

    except Exception as exc:
        logger.exception("BBPS payment-status check failed.")

        raise BBPSProviderError(
            "Unable to verify provider payment status."
        ) from exc
