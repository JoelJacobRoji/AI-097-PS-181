"""Calculate shortfalls from quantities asserted as verified by the caller."""

from decimal import Decimal, InvalidOperation, localcontext

from src.compliance.obligations import calculate_category_obligations


def _applied_tonnes(applied_tonnes):
    """Read a non-negative, kilogram-precision quantity."""
    if not isinstance(applied_tonnes, (str, Decimal)):
        raise ValueError("Applied tonnes must be a decimal string or Decimal")
    try:
        applied = Decimal(applied_tonnes)
    except InvalidOperation as exc:
        raise ValueError("Applied tonnes must be a valid decimal number") from exc
    if not applied.is_finite() or applied < 0:
        raise ValueError("Applied tonnes must be finite and non-negative")
    try:
        with localcontext() as context:
            context.prec = 28
            applied_kg = applied.quantize(Decimal("0.001"))
    except InvalidOperation as exc:
        raise ValueError("Applied tonnes are too large") from exc
    if applied_kg != applied:
        raise ValueError("Applied tonnes must not exceed three decimal places")
    return applied_kg


def calculate_recycling_shortfall(pibo, fy_start_year, fy_number, category, applied_tonnes):
    """Return a recycling target and its remaining shortfall for one category.

    The caller must verify all certificate applications and their quantities.
    This function does not validate, allocate, consume or track certificates.
    Category I RC and Category IV composting shortfalls are separate and are
    not calculated here. Output and command formats are provisional.
    """
    if category not in ("I", "II", "III"):
        raise ValueError("Recycling shortfall is supported for categories I, II and III")
    applied_kg = _applied_tonnes(applied_tonnes)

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


def calculate_composting_shortfall(pibo, fy_start_year, fy_number, verified_tonnes):
    """Calculate Category IV shortfall without verifying the supplied quantity."""
    applied = _applied_tonnes(verified_tonnes)
    obligations = calculate_category_obligations(pibo, fy_start_year, fy_number, "IV")
    target = obligations["composting"]
    if applied > target:
        raise ValueError("Applied tonnes cannot exceed the composting target")
    return {"pibo_id": pibo.pibo_id, "fy_start_year": fy_start_year, "category": "IV",
            "composting_target": target, "caller_verified_composting": applied,
            "composting_shortfall": target - applied,
            "verification_status": "CALLER_ASSERTED_NOT_CHECKED"}
