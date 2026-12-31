"""Connect PIBO records to BR-01, BR-02 and BR-04 calculations."""

from decimal import Decimal

from src.compliance.target_base import calculate_target_base
from src.compliance.recycling_targets import calculate_targets
from src.compliance.recycled_content import calculate_recycled_content_obligation


def calculate_category_obligations(pibo, fy_start_year, fy_number, category):
    """Calculate one category's targets for one PIBO and financial year.

    FY number is supplied separately because the start of FY1 is unresolved.
    When either of the immediately previous two FYs is missing, use the latest
    available earlier record as a provisional interpretation of BR-01.
    """
    if type(fy_start_year) is not int or fy_start_year < 1:
        raise ValueError("Financial year start must be a positive year")
    if category not in ("I", "II", "III", "IV"):
        raise ValueError("Category must be I, II, III or IV")

    recent = [pibo.get_quantity(year, category)
              for year in (fy_start_year - 2, fy_start_year - 1)]
    if all(quantity is not None for quantity in recent):
        history = recent
    else:
        earlier_years = [year for year, recorded_category in pibo.quantities
                         if year < fy_start_year and recorded_category == category]
        if not earlier_years:
            raise ValueError("No earlier FY quantity is available for this category")
        history = [pibo.get_quantity(max(earlier_years), category)]

    target_base = calculate_target_base(history)
    targets = calculate_targets(target_base, category, fy_number)
    rc_obligation = Decimal("0.000")
    if category == "I":
        current_quantity = pibo.get_quantity(fy_start_year, category)
        if current_quantity is None:
            raise ValueError("Current FY Category I quantity is required for the RC obligation")
        rc_obligation = calculate_recycled_content_obligation(current_quantity)

    return {
        "pibo_id": pibo.pibo_id,
        "fy_start_year": fy_start_year,
        "category": category,
        "target_base": target_base,
        "recycling": targets["recycling"],
        "composting": targets["composting"],
        "recycled_content": rc_obligation,
    }
