"""Provisional whole-certificate transfers and buyer fees (BR-12)."""

from decimal import Decimal, InvalidOperation

from src.rule_error import RuleError


def transfer_certificate(certificate, buyer_id, on_date, trade_value):
    """Transfer all valid tonnes once and return exact buyer fees.

    The caller checks that the buyer is a registered PIBO. Partial transfers,
    fee rounding and the initial ownership/lifecycle rules are unresolved;
    this provisional operation transfers all valid tonnes as one whole lot.
    """
    if not isinstance(buyer_id, str) or not buyer_id.strip():
        raise ValueError("Buyer ID must be a non-empty string")
    if not isinstance(trade_value, (str, Decimal)):
        raise ValueError("Trade value must be a decimal string or Decimal")
    try:
        value = Decimal(trade_value)
    except InvalidOperation as exc:
        raise ValueError("Trade value must be a valid decimal number") from exc
    if not value.is_finite() or value < 0:
        raise ValueError("Trade value must be finite and non-negative")

    certificate.update_expiry(on_date)
    if certificate.transferred_once:
        raise RuleError("BR-12",
                        "A certificate can be transferred only once")
    if certificate.applied_tonnes > 0:
        raise RuleError(
            "BR-12",
            "An applied or partially applied certificate cannot be transferred"
        )
    if certificate.status != "LISTED":
        raise RuleError("BR-05" if certificate.status == "EXPIRED" else "BR-12",
                        "Only a listed, unexpired certificate can be transferred")
    if certificate.valid_tonnes < 1 or certificate.valid_tonnes != certificate.valid_tonnes.to_integral_value():
        raise RuleError("BR-12",
                        "This provisional operation requires a whole-certificate lot of at least one tonne")

    platform_fee = value * Decimal("0.005")
    gst = platform_fee * Decimal("0.18")
    certificate.status = "TRANSFERRED"
    certificate.owner_id = buyer_id
    certificate.transferred_once = True
    certificate.last_event_date = on_date
    certificate.rule_evaluations.append({"rule_id": "BR-05", "event": "TRANSFER_DATE_CHECK",
                                         "outcome": "VALID", "on_date": on_date.isoformat()})
    certificate.rule_evaluations.append({"rule_id": "BR-12", "event": "WHOLE_CERTIFICATE_TRANSFER",
                                         "outcome": "COMPLETED", "on_date": on_date.isoformat(),
                                         "buyer_id": buyer_id, "trade_value": str(value),
                                         "platform_fee": str(platform_fee), "gst": str(gst)})
    return {"platform_fee": platform_fee, "gst": gst, "total_fee": platform_fee + gst}
