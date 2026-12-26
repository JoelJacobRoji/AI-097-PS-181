"""Calculate BR-10 EC for a shortfall that is subject to compensation."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_environmental_compensation(
    shortfall, category, previous_year_shortfall, two_years_ago_shortfall
):
    """Return EC rounded half-up to a whole rupee for one category.

    The two history flags refer to this PIBO and the same category. The
    caller must first decide whether BR-09 permits deferral without EC.
    Amounts are accepted as decimal strings or Decimal values in tonnes.
    """
    if not isinstance(shortfall, (str, Decimal)):
        raise ValueError("Shortfall must be a decimal string or Decimal")
    try:
        tonnes = Decimal(shortfall)
    except InvalidOperation as exc:
        raise ValueError("Shortfall must be a valid decimal number") from exc
    if not tonnes.is_finite() or tonnes < 0:
        raise ValueError("Shortfall must be finite and non-negative")
    if not isinstance(previous_year_shortfall, bool) or not isinstance(two_years_ago_shortfall, bool):
        raise ValueError("Shortfall history must be True or False")

    rates = {"I": 5000, "II": 7500, "III": 10000, "IV": 5000}
    if not isinstance(category, str) or category not in rates:
        raise ValueError("Category must be I, II, III or IV")

    if previous_year_shortfall and two_years_ago_shortfall:
        multiplier = Decimal("2")
    elif previous_year_shortfall:
        multiplier = Decimal("1.5")
    else:
        multiplier = Decimal("1")

    compensation = tonnes * Decimal(rates[category]) * multiplier
    return compensation.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
