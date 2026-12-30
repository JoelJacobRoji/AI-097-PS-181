"""Inspect existing Category I allocation without closing the year."""

from decimal import Decimal


def get_category_i_report(pibo_id, fy_start_year, allocation_states):
    """Return separate RC and recycling balances and their application records."""
    if type(fy_start_year) is not int or not 3 <= fy_start_year <= 9998:
        raise ValueError("FY start must be a supported year")
    state = allocation_states.get((pibo_id, fy_start_year, "I"))
    if state is None:
        raise ValueError("Run Category I allocation before requesting its report")

    applications = [dict(entry) for entry in state["applications"]]
    rc_total = Decimal("0")
    recycling_total = Decimal("0")
    for entry in applications:
        if entry["purpose"] == "RC":
            rc_total += Decimal(entry["tonnes"])
        elif entry["purpose"] == "RECYCLING":
            recycling_total += Decimal(entry["tonnes"])
        else:
            raise ValueError("Unknown Category I application purpose")
    if rc_total != state["rc_applied"] or recycling_total != state["recycling_applied"]:
        raise ValueError("Category I application records do not match allocation totals")

    return {"pibo_id": pibo_id, "fy_start_year": fy_start_year, "category": "I",
            "report_status": "PROVISIONAL_ALLOCATION_ONLY",
            "last_allocation_date": state.get("last_allocation_date", state["last_date"]).isoformat(),
            "year_closed": state.get("closed", False),
            "rc_target": str(state["rc_target"]), "rc_applied": str(state["rc_applied"]),
            "rc_shortfall": str(state["rc_target"] - state["rc_applied"]),
            "recycling_target": str(state["recycling_target"]),
            "recycling_applied": str(state["recycling_applied"]),
            "recycling_shortfall": str(state["recycling_target"] - state["recycling_applied"]),
            "carry_forward_applied": str(state["carried_applied"]),
            "applications": applications, "rule_ids_status": "PARTIAL",
            "rule_evaluations": [dict(entry) for entry in state["rule_evaluations"]]}
