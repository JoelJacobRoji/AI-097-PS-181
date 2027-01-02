"""Independent BR-12 certificate trading and buyer fees."""

from decimal import Decimal, DecimalException, Inexact, localcontext

from .certificate import Certificate, as_tonnes
from .lifecycle import record_transfer
from src.rule_error import RuleError


class TradeCalculationError(ValueError):
    """Arithmetic failure, distinct from malformed trade input."""


def calculate_trade_fees(trade_value):
    """Return exact, unrounded buyer charges for the total trade value."""

    if not isinstance(trade_value, (str, Decimal)):
        raise ValueError("Trade value must be a decimal string or Decimal.")

    try:
        value = Decimal(trade_value)
    except DecimalException as exc:
        raise ValueError("Trade value must be a valid decimal number") from exc
    if not value.is_finite() or value < 0:
        raise ValueError("Trade value must be finite and non-negative")

    try:
        with localcontext() as context:
            context.prec = max(28, len(value.as_tuple().digits) + 8)
            context.traps[Inexact] = True
            fee = value * Decimal("0.005")
            gst = fee * Decimal("0.18")
            total = fee + gst
    except DecimalException as exc:
        raise TradeCalculationError("Unsupported trade calculation") from exc

    return {
        "platform_fee": fee,
        "gst": gst,
        "total_fee": total
    }


def transfer_certificate(cert: Certificate, buyer_id, on_date, trade_value):
    """Transfer a listed whole certificate and return the buyer charges.

    The caller must verify buyer registration. Whole-certificate transfers
    and unrounded fees follow the provisional team implementation.
    """

    fees = calculate_trade_fees(trade_value)

    # Existing lifecycle logic enforces expiry, status, lot size and one trade.
    record_transfer(cert, buyer_id, on_date)

    cert.rule_evaluations.append({
        "rule_id": "BR-12",
        "event": "WHOLE_CERTIFICATE_TRANSFER",
        "outcome": "COMPLETED",
        "on_date": on_date.isoformat(),
        "buyer_id": cert.owner_id,
        "trade_value": str(Decimal(trade_value)),
        "platform_fee": str(fees["platform_fee"]),
        "gst": str(fees["gst"])
    })

    return fees


def transfer_partial_certificate(cert, buyer_id, on_date, trade_value, tonnes, remainder_id):
    """Transfer one whole-tonne lot and return a processor-held remainder."""
    amount = as_tonnes(tonnes)
    if amount < 1 or amount != amount.to_integral_value() or amount >= cert.valid_tonnes:
        raise RuleError("BR-12", "Partial trade must be a whole-tonne lot smaller than the valid balance")
    if not isinstance(remainder_id, str) or not remainder_id.strip() or remainder_id == cert.certificate_id:
        raise ValueError("A distinct remainder certificate ID is required")
    fees = calculate_trade_fees(trade_value)
    remainder = record_transfer(cert, buyer_id, on_date, amount, remainder_id)
    cert.rule_evaluations.append({
        "rule_id": "BR-12", "event": "PARTIAL_CERTIFICATE_TRANSFER", "outcome": "COMPLETED",
        "on_date": on_date.isoformat(), "buyer_id": cert.owner_id,
        "trade_value": str(Decimal(trade_value)), "platform_fee": str(fees["platform_fee"]),
        "gst": str(fees["gst"]), "tonnes": str(amount), "remainder_certificate_id": remainder_id,
    })
    return fees, remainder
