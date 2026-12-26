"""Calculate BR-11 refunds for fully fulfilled past shortfalls."""

from datetime import date
from decimal import Decimal, InvalidOperation


def calculate_full_shortfall_refund(ec_paid, shortfall_fy_end, fulfilled_on):
    """Return the exact refund for a fully fulfilled shortfall.

    The caller must first verify the EC was paid, the entire shortfall was
    fulfilled and all certificates satisfy BR-11. Anniversary boundaries and
    refund rounding are unresolved: exact anniversaries raise an error and
    the result is returned without rounding.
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

    one_year = date(shortfall_fy_end.year + 1, 3, 31)
    two_years = date(shortfall_fy_end.year + 2, 3, 31)
    three_years = date(shortfall_fy_end.year + 3, 3, 31)

    if fulfilled_on in (one_year, two_years, three_years):
        raise ValueError("Refund anniversary boundary needs clarification")
    if fulfilled_on < one_year:
        rate = Decimal("0.75")
    elif fulfilled_on < two_years:
        rate = Decimal("0.60")
    elif fulfilled_on < three_years:
        rate = Decimal("0.40")
    else:
        rate = Decimal("0")

    return amount * rate
