"""BR-02 targets for one plastic category and financial year."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_targets(target_base, category, financial_year_number):
    """Return recycling and composting targets in tonnes.

    financial_year_number is 1 for FY1, 2 for FY2, and so on. How FY1 maps
    to calendar dates is awaiting clarification from the organisers.
    Target rounding and Category IV's target base are provisional.
    """
    if not isinstance(target_base, (str, Decimal)):
        raise ValueError("Target base must be a decimal string or Decimal")
    try:
        base = Decimal(target_base)
    except InvalidOperation as exc:
        raise ValueError("Target base must be a valid decimal number") from exc
    if not base.is_finite() or base < 0:
        raise ValueError("Target base must be finite and non-negative")
    if type(financial_year_number) is not int or financial_year_number < 1:
        raise ValueError("Financial year number must be a positive whole number")

    recycling_rates = {
        "I": (50, 80),
        "II": (30, 70),
        "III": (30, 60),
    }
    if category == "IV":
        recycling = Decimal("0")
        composting = base
    elif category in recycling_rates:
        starting_rate, maximum_rate = recycling_rates[category]
        rate = min(starting_rate + 10 * (financial_year_number - 1), maximum_rate)
        recycling = base * Decimal(rate) / Decimal("100")
        composting = Decimal("0")
    else:
        raise ValueError("Category must be I, II, III or IV")

    precision = Decimal("0.001")
    return {
        "recycling": recycling.quantize(precision, rounding=ROUND_HALF_UP),
        "composting": composting.quantize(precision, rounding=ROUND_HALF_UP),
    }
