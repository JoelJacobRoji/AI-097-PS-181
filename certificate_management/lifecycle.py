
"""Standalone certificate lifecycle transitions."""

from datetime import date
from decimal import Decimal

from .certificate import Certificate, as_tonnes


from src.rule_error import RuleError


def update_expiry(cert: Certificate, on_date: date) -> str:

    if type(on_date) is not date:
        raise ValueError("Event date must be a calendar date.")

    if on_date < cert.last_event_date:
        raise RuleError(
            "BR-05", "Certificate events must be processed in date order"
        )

    outstanding = (
        cert.status in ("ISSUED", "LISTED", "TRANSFERRED")
        or (
            cert.status == "APPLIED"
            and cert.applied_tonnes < cert.valid_tonnes
        )
    )

    if outstanding and on_date >= cert.expiry_date():
        cert.status = "EXPIRED"
        cert.last_event_date = on_date

        cert.rule_evaluations.append({
            "rule_id": "BR-05",
            "event": "EXPIRY_TRANSITION",
            "outcome": "EXPIRED",
            "on_date": on_date.isoformat()
        })

    return cert.status


def list_certificate(cert: Certificate, on_date: date) -> None:

    update_expiry(cert, on_date)

    if cert.status == "EXPIRED":
        raise RuleError(
            "BR-05", "Only an issued, unexpired certificate can be listed"
        )

    if cert.status != "ISSUED" or cert.applied_tonnes > 0 or cert.retained_after_partial_trade:
        raise RuleError(
            "BR-12", "Only an issued, unexpired, unapplied certificate can be listed"
        )

    if cert.valid_tonnes <= 0:
        raise RuleError("BR-06", "Certificate has no valid tonnes.")

    cert.status = "LISTED"
    cert.last_event_date = on_date
    cert.rule_evaluations.append({
        "rule_id": "BR-05", "event": "LISTING_DATE_CHECK",
        "outcome": "VALID", "on_date": on_date.isoformat()
    })


def record_transfer(
    cert: Certificate, buyer_id: str, on_date: date, lot_tonnes=None, remainder_id=None
):
    """Record a transfer and return any remainder for the caller to register.

    The caller validates buyer registration, fees and remainder-ID uniqueness.
    """

    if not isinstance(buyer_id, str) or not buyer_id.strip():
        raise ValueError("Buyer ID is required.")

    update_expiry(cert, on_date)

    if cert.status == "EXPIRED":
        raise RuleError(
            "BR-05", "Only a listed, unexpired certificate can be transferred"
        )

    if cert.transferred_once or cert.retained_after_partial_trade:
        raise RuleError("BR-12", "A certificate can be transferred only once")
    if cert.applied_tonnes > 0:
        raise RuleError("BR-12", "An applied certificate cannot be transferred")
    if cert.status != "LISTED":
        raise RuleError("BR-12", "Only a listed, unexpired certificate can be transferred")

    lot = cert.valid_tonnes if lot_tonnes is None else as_tonnes(lot_tonnes)
    if lot < 1 or lot != lot.to_integral_value() or lot > cert.valid_tonnes:
        raise RuleError(
            "BR-12", "Transfer requires a whole lot of at least one tonne."
        )

    remainder = None
    if lot < cert.valid_tonnes:
        if not isinstance(remainder_id, str) or not remainder_id.strip() or remainder_id == cert.certificate_id:
            raise ValueError("A distinct remainder certificate ID is required")
        remainder = Certificate(remainder_id, cert.processor_id, cert.category, cert.certificate_type,
                                cert.rc_flag, cert.generation_date, cert.valid_tonnes - lot,
                                cert.invalid_tonnes)
        remainder.parent_certificate_id = cert.certificate_id
        remainder.retained_after_partial_trade = True
        remainder.last_event_date = on_date
        remainder.rule_evaluations = [dict(entry) for entry in cert.rule_evaluations]
        cert.valid_tonnes = lot
        cert.invalid_tonnes = Decimal("0.000")

    cert.owner_id = buyer_id
    cert.transferred_once = True
    cert.status = "TRANSFERRED"
    cert.last_event_date = on_date
    cert.rule_evaluations.append({
        "rule_id": "BR-05", "event": "TRANSFER_DATE_CHECK",
        "outcome": "VALID", "on_date": on_date.isoformat()
    })
    return remainder


def revoke_certificate(cert: Certificate, on_date: date) -> None:
    """Provisionally revoke only an unused, unexpired certificate."""
    update_expiry(cert, on_date)
    if cert.status not in ("ISSUED", "LISTED", "TRANSFERRED"):
        raise RuleError(None, "Only an unused, unexpired certificate can be revoked")
    if cert.applied_tonnes != 0:
        raise RuleError(None, "A certificate with applied tonnes cannot be revoked")
    cert.status = "REVOKED"
    cert.revoked_on = on_date.isoformat()
    cert.last_event_date = on_date


def record_application(
    cert: Certificate, tonnes, on_date: date
) -> None:
    """Record a quantity after the allocation module approves eligibility."""

    quantity = as_tonnes(tonnes)

    update_expiry(cert, on_date)

    if cert.status == "EXPIRED":
        raise RuleError(
            "BR-05", "Expired certificate cannot be applied."
        )

    if (
        cert.status not in ("TRANSFERRED", "APPLIED")
        or cert.owner_id is None
    ):
        raise RuleError(
            None, "Certificate status does not permit application."
        )

    remaining = cert.valid_tonnes - cert.applied_tonnes

    if quantity <= Decimal("0") or quantity > remaining:
        raise RuleError(
            None, "Application exceeds available certificate tonnes."
        )

    cert.applied_tonnes += quantity
    cert.status = "APPLIED"
    cert.last_event_date = on_date
