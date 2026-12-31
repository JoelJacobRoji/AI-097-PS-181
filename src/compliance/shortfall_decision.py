"""Apply the provisional deferral and EC decision to one shortfall."""

from decimal import Decimal

from src.compliance.carry_forward import is_shortfall_within_five_percent
from src.compliance.environmental_compensation import calculate_environmental_compensation


def decide_shortfall(target, shortfall, category, request_deferral,
                     previous_shortfall, previous_deferred, earlier_shortfall, earlier_deferred):
    """Return a decision using explicitly supplied history for the same category."""
    flags = (request_deferral, previous_shortfall, previous_deferred, earlier_shortfall, earlier_deferred)
    if any(type(flag) is not bool for flag in flags):
        raise ValueError("Deferral request and history values must be true or false")
    if (previous_deferred and not previous_shortfall) or (earlier_deferred and not earlier_shortfall):
        raise ValueError("A deferred year must have a shortfall")
    if category not in ("I", "II", "III", "IV"):
        raise ValueError("Category must be I, II, III or IV")
    eligible_size = is_shortfall_within_five_percent(target, shortfall)
    if Decimal(shortfall) > Decimal(target):
        raise ValueError("Shortfall cannot exceed the target")
    used_recently = previous_deferred or earlier_deferred
    deferred = request_deferral and eligible_size and not used_recently

    if deferred:
        status = "GRANTED"
    elif not request_deferral:
        status = "NOT_REQUESTED"
    elif Decimal(shortfall) == 0:
        status = "NO_SHORTFALL"
    elif not eligible_size:
        status = "OVER_FIVE_PERCENT"
    else:
        status = "ALREADY_USED_IN_WINDOW"

    ec = Decimal("0") if deferred else calculate_environmental_compensation(
        shortfall, category, previous_shortfall, earlier_shortfall)
    return {"deferred": deferred, "deferral_status": status, "ec_payable": ec}
