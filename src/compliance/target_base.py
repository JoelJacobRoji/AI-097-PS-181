"""Calculate the BR-01 target base for one PIBO and plastic category."""

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def calculate_target_base(previous_quantities):
    """Return the target base in tonnes, rounded to three decimal places.

    Supply available previous FY quantities in chronological order, oldest
    first, for one PIBO and category. Use decimal strings or Decimal values.
    Zero is a valid quantity; omit missing years rather than using zero.

    Provisional pending organiser clarification: reject an empty history and
    round the result half-up when it falls between thousandths of a tonne.
    """
    if not previous_quantities:
        raise ValueError("At least one previous financial year is required")

    quantities = []
    for value in previous_quantities:
        if not isinstance(value, (str, Decimal)):
            raise ValueError("Quantities must be decimal strings or Decimal values")
        try:
            quantity = Decimal(value)
        except InvalidOperation as exc:
            raise ValueError("Quantities must be valid decimal numbers") from exc
        if not quantity.is_finite() or quantity < 0:
            raise ValueError("Quantities must be finite and non-negative")
        quantities.append(quantity)

    if len(quantities) == 1:
        target_base = quantities[-1]
    else:
        target_base = (quantities[-2] + quantities[-1]) / 2

    return target_base.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
