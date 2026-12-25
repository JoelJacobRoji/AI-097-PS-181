"""Calculate the Category I recycled-content obligation (BR-04)."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_recycled_content_obligation(current_category_i_quantity):
    """Return 30% of the current FY's Category I quantity, in tonnes.

    Accept a decimal string or Decimal. Half-up rounding to three decimals is
    provisional until the organisers clarify the rounding policy.
    """
    if not isinstance(current_category_i_quantity, (str, Decimal)):
        raise ValueError("Quantity must be a decimal string or Decimal")

    try:
        quantity = Decimal(current_category_i_quantity)
    except InvalidOperation as exc:
        raise ValueError("Quantity must be a valid decimal number") from exc

    if not quantity.is_finite() or quantity < 0:
        raise ValueError("Quantity must be finite and non-negative")

    obligation = quantity * Decimal("0.30")
    return obligation.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
