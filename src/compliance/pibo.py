"""PIBO details and annual category-wise plastic quantities."""

from decimal import Decimal, InvalidOperation, localcontext


class Pibo:
    """A PIBO and its placed-on-market records, kept in memory."""

    def __init__(self, pibo_id, name, pibo_type):
        for value in (pibo_id, name, pibo_type):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("PIBO ID, name and type must be non-empty strings")
        self.pibo_id = pibo_id
        self.name = name
        self.pibo_type = pibo_type
        self.quantities = {}

    def record_quantity(self, fy_start_year, category, quantity):
        """Record tonnes for one category and FY, e.g. 2025 means 2025-26."""
        if type(fy_start_year) is not int or fy_start_year < 1:
            raise ValueError("Financial year start must be a positive year")
        if category not in ("I", "II", "III", "IV"):
            raise ValueError("Category must be I, II, III or IV")
        if not isinstance(quantity, (str, Decimal)):
            raise ValueError("Quantity must be a decimal string or Decimal")
        try:
            tonnes = Decimal(quantity)
        except InvalidOperation as exc:
            raise ValueError("Quantity must be a valid decimal number") from exc
        if not tonnes.is_finite() or tonnes < 0:
            raise ValueError("Quantity must be finite and non-negative")
        try:
            with localcontext() as context:
                context.prec = 28
                stored = tonnes.quantize(Decimal("0.001"))
        except InvalidOperation as exc:
            raise ValueError("Quantity is too large to record") from exc
        if stored != tonnes:
            raise ValueError("Quantity must not exceed three decimal places")
        key = (fy_start_year, category)
        if key in self.quantities:
            raise ValueError("A quantity is already recorded for that FY and category")
        self.quantities[key] = stored

    def get_quantity(self, fy_start_year, category):
        """Return recorded tonnes, or None if no record exists."""
        return self.quantities.get((fy_start_year, category))
