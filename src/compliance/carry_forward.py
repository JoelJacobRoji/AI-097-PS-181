"""Calculate the numerical limits specified in BR-09."""

from decimal import Decimal, InvalidOperation


def _quantity(value):
    """Read a finite, non-negative tonnage without binary float rounding."""
    if not isinstance(value, (str, Decimal)):
        raise ValueError("Quantity must be a decimal string or Decimal")
    try:
        quantity = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Quantity must be a valid decimal number") from exc
    if not quantity.is_finite() or quantity < 0:
        raise ValueError("Quantity must be finite and non-negative")
    return quantity


def carry_forward_limit(next_year_target):
    """Return the exact 10% limit, before any tonne rounding policy."""
    return _quantity(next_year_target) * Decimal("0.10")


def is_shortfall_within_five_percent(target, shortfall):
    """Check the size of a positive shortfall, not its deferral history."""
    target = _quantity(target)
    shortfall = _quantity(shortfall)
    return shortfall > 0 and shortfall <= target * Decimal("0.05")
