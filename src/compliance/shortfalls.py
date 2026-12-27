"""Calculate a recycling shortfall from already-verified applied tonnes."""

from decimal import Decimal, InvalidOperation

from src.compliance.obligations import calculate_category_obligations


def calculate_recycling_shortfall(pibo, fy_start_year, fy_number, category, applied_tonnes):
    """Return a recycling target and its remaining shortfall for one category.

    The caller must verify all certificate applications and their quantities.
    This function does not validate, allocate, consume or track certificates.
    Category I RC and Category IV composting shortfalls are separate and are
    not calculated here. Output and command formats are provisional.
    """
    if category not in ("I", "II", "III"):
        raise ValueError("Recycling shortfall is supported for categories I, II and III")
    if not isinstance(applied_tonnes, (str, Decimal)):
        raise ValueError("Applied tonnes must be a decimal string or Decimal")
    try:
        applied = Decimal(applied_tonnes)
    except InvalidOperation as exc:
        raise ValueError("Applied tonnes must be a valid decimal number") from exc
    if not applied.is_finite() or applied < 0:
        raise ValueError("Applied tonnes must be finite and non-negative")
    try:
        applied_kg = applied.quantize(Decimal("0.001"))
    except InvalidOperation as exc:
        raise ValueError("Applied tonnes are too large") from exc
    if applied_kg != applied:
        raise ValueError("Applied tonnes must not exceed three decimal places")

    obligations = calculate_category_obligations(pibo, fy_start_year, fy_number, category)
    target = obligations["recycling"]
    if applied_kg > target:
        raise ValueError("Applied tonnes cannot exceed the recycling target")

    return {
        "pibo_id": pibo.pibo_id,
        "fy_start_year": fy_start_year,
        "category": category,
        "recycling_target": target,
        "applied_recycling": applied_kg,
        "recycling_shortfall": target - applied_kg,
    }
