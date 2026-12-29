"""Combine existing results into a limited company-level overview."""

from decimal import Decimal

from src.compliance.category_i_report import get_category_i_report
from src.compliance.obligations import calculate_category_obligations


def _open_recycling_report(pibo_id, fy_start_year, category, state):
    """Show allocation so far without treating it as a year-end decision."""
    applications = [dict(entry) for entry in state["applications"]]
    applied = sum((Decimal(entry["tonnes"]) for entry in applications), Decimal("0"))
    if applied != state["total_applied"]:
        raise ValueError("Applied certificate records do not match the allocation total")
    return {"pibo_id": pibo_id, "fy_start_year": fy_start_year, "category": category,
            "report_status": "PROVISIONAL_OPEN_ALLOCATION",
            "last_allocation_date": state["last_date"].isoformat(),
            "target": str(state["target"]), "applied": str(state["total_applied"]),
            "shortfall": str(state["target"] - state["total_applied"]),
            "carry_forward_applied": str(state["carried_applied"]),
            "eol_applied": str(state["eol_applied"]),
            "cross_category_applied": str(state["cross_applied"]),
            "applications": applications, "rule_ids_status": "PARTIAL",
            "rule_evaluations": [dict(entry) for entry in state["rule_evaluations"]]}


def get_company_overview(pibo, fy_start_year, fy_number, allocation_states, year_histories):
    """Show available category results without treating missing reports as zero."""
    if type(fy_start_year) is not int or not 3 <= fy_start_year <= 9998:
        raise ValueError("FY start must be a supported year")
    if type(fy_number) is not int or fy_number < 1:
        raise ValueError("Financial year number must be a positive whole number")
    for (pibo_id, year, _), state in allocation_states.items():
        if pibo_id == pibo.pibo_id and year == fy_start_year and state["fy_number"] != fy_number:
            raise ValueError("FY number must match existing allocations for this PIBO and year")

    key = (pibo.pibo_id, fy_start_year, "I")
    history_i = year_histories.get((pibo.pibo_id, "I"))
    if history_i is not None and fy_start_year in history_i.records:
        report = history_i.get_report(fy_start_year)
        category_i = {"status": "CLOSED", "report": {
            name: str(value) if isinstance(value, Decimal) else value
            for name, value in report.items()}}
    elif key in allocation_states:
        category_i = {"status": "ALLOCATION_AVAILABLE",
                      "report": get_category_i_report(pibo.pibo_id, fy_start_year, allocation_states)}
    else:
        category_i = {"status": "NO_ALLOCATION"}

    categories = {"I": category_i}
    for category in ("II", "III"):
        history = year_histories.get((pibo.pibo_id, category))
        if history is not None and fy_start_year in history.records:
            report = history.get_report(fy_start_year)
            categories[category] = {"status": "CLOSED", "report": {
                name: str(value) if isinstance(value, Decimal) else value
                for name, value in report.items()}}
        elif (pibo.pibo_id, fy_start_year, category) in allocation_states:
            state = allocation_states[(pibo.pibo_id, fy_start_year, category)]
            categories[category] = {"status": "ALLOCATION_NOT_CLOSED", "report":
                                    _open_recycling_report(pibo.pibo_id, fy_start_year, category, state)}
        else:
            categories[category] = {"status": "NO_CLOSED_REPORT"}

    has_earlier_iv = any(year < fy_start_year and category == "IV"
                         for year, category in pibo.quantities)
    if has_earlier_iv:
        targets = calculate_category_obligations(pibo, fy_start_year, fy_number, "IV")
        categories["IV"] = {"status": "PROVISIONAL_TARGET_ONLY",
                            "target_base": str(targets["target_base"]),
                            "composting_target": str(targets["composting"]),
                            "fulfilment_status": "NOT_IMPLEMENTED"}
    else:
        categories["IV"] = {"status": "NO_EARLIER_QUANTITY"}

    return {"pibo_id": pibo.pibo_id, "fy_start_year": fy_start_year, "fy_number": fy_number,
            "report_status": "PROVISIONAL_INCOMPLETE", "categories": categories}
