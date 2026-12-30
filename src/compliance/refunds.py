"""Calculate BR-11 refunds for fully fulfilled past shortfalls."""

from datetime import date
from decimal import Decimal, InvalidOperation


def calculate_full_shortfall_refund(ec_paid, shortfall_fy_end, fulfilled_on):
    """Return the exact refund for a fully fulfilled shortfall.

    The caller must first verify the EC was paid, the entire shortfall was
    fulfilled and all certificates satisfy BR-11. An anniversary is included
    in its corresponding bracket; this interpretation is provisional. Refund
    rounding remains unresolved, so the result is returned without rounding.
    """
    if not isinstance(ec_paid, (str, Decimal)):
        raise ValueError("EC paid must be a decimal string or Decimal")
    try:
        amount = Decimal(ec_paid)
    except InvalidOperation as exc:
        raise ValueError("EC paid must be a valid decimal number") from exc
    if not amount.is_finite() or amount < 0:
        raise ValueError("EC paid must be finite and non-negative")

    if type(shortfall_fy_end) is not date or type(fulfilled_on) is not date:
        raise ValueError("Dates must be date objects")
    if (shortfall_fy_end.month, shortfall_fy_end.day) != (3, 31):
        raise ValueError("The shortfall financial year must end on 31 March")
    if fulfilled_on <= shortfall_fy_end:
        raise ValueError("Fulfilment must occur after the shortfall FY ends")

    def within_years(years):
        anniversary_year = shortfall_fy_end.year + years
        # Every representable date is before an anniversary beyond year 9999.
        return anniversary_year > 9999 or fulfilled_on <= date(anniversary_year, 3, 31)

    if within_years(1):
        rate = Decimal("0.75")
    elif within_years(2):
        rate = Decimal("0.60")
    elif within_years(3):
        rate = Decimal("0.40")
    else:
        rate = Decimal("0")

    return amount * rate
