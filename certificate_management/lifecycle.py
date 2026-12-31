
"""Standalone certificate lifecycle transitions."""

from datetime import date
from decimal import Decimal

from .certificate import Certificate, as_tonnes


class RuleError(ValueError):
    def __init__(self, rule_id, message):
        super().__init__(message)
        self.rule_id = rule_id


def update_expiry(cert: Certificate, on_date: date) -> str:

    if type(on_date) is not date:
        raise ValueError("Event date must be a calendar date.")

    if on_date < cert.last_event_date:
        raise RuleError(
            "BR-05", "Certificate events must be in date order."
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
            "on_date": on_date.isoformat()
        })

    return cert.status


def list_certificate(cert: Certificate, on_date: date) -> None:

    update_expiry(cert, on_date)

    if cert.status == "EXPIRED":
        raise RuleError(
            "BR-05", "Expired certificate cannot be listed."
        )

    if cert.status != "ISSUED" or cert.applied_tonnes > 0:
        raise RuleError(
            "BR-12", "Only an unapplied issued certificate can be listed."
        )

    if cert.valid_tonnes <= 0:
        raise RuleError("BR-06", "Certificate has no valid tonnes.")

    cert.status = "LISTED"
    cert.last_event_date = on_date


def record_transfer(
    cert: Certificate, buyer_id: str, on_date: date
) -> None:
    """Record a whole-certificate transfer; caller validates buyer registration and fees."""

    if not isinstance(buyer_id, str) or not buyer_id.strip():
        raise ValueError("Buyer ID is required.")

    update_expiry(cert, on_date)

    if cert.status == "EXPIRED":
        raise RuleError(
            "BR-05", "Expired certificate cannot be transferred."
        )

    if (
        cert.transferred_once
        or cert.applied_tonnes > 0
        or cert.status != "LISTED"
    ):
        raise RuleError(
            "BR-12", "Certificate is not eligible for transfer."
        )

    if (
        cert.valid_tonnes < 1
        or cert.valid_tonnes != cert.valid_tonnes.to_integral_value()
    ):
        raise RuleError(
            "BR-12", "Transfer requires a whole lot of at least one tonne."
        )

    cert.owner_id = buyer_id.strip()
    cert.transferred_once = True
    cert.status = "TRANSFERRED"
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
