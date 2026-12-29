"""Preview a carry-forward cap from a recorded year-end inventory."""

from datetime import date
from decimal import Decimal, ROUND_DOWN

from src.compliance.carry_forward import carry_forward_limit
from src.compliance.obligations import calculate_category_obligations


def preview_carry_forward(pibo, history, source_year, next_fy_number, allocation_states):
    """Compute a provisional upper bound, without applying certificates."""
    if pibo.pibo_id != history.pibo_id:
        raise ValueError("PIBO does not match the recycling history")
    if type(source_year) is not int or source_year not in history.records:
        raise ValueError("No closed recycling year exists for this FY")
    if type(next_fy_number) is not int or next_fy_number < 1:
        raise ValueError("Next FY number must be a positive whole number")
    record = history.records[source_year]
    if record["unused_inventory_status"] != "CAPTURED_PROVISIONAL":
        raise ValueError("Capture the year-end unused certificate inventory first")
    source_state = allocation_states[(pibo.pibo_id, source_year, history.category)]
    if next_fy_number != source_state["fy_number"] + 1:
        raise ValueError("Next FY number must follow the source FY number")
    next_year = source_year + 1
    for (pibo_id, year, _), state in allocation_states.items():
        if pibo_id == pibo.pibo_id and year == next_year and state["fy_number"] != next_fy_number:
            raise ValueError("Next FY number must match existing allocations")

    target = calculate_category_obligations(pibo, next_year, next_fy_number, history.category)["recycling"]
    cap = carry_forward_limit(target).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    start = date(next_year, 4, 1)
    compatible = Decimal("0.000")
    certificates = []
    for entry in record["unused_certificates"]:
        if date.fromisoformat(entry["expiry_date"]) <= start:
            reason = "EXPIRED_AT_FY_START"
        elif entry["certificate_type"] == "RECYCLING":
            reason = "DATE_AND_TYPE_COMPATIBLE"
        elif history.category == "III" and entry["certificate_type"] == "EOL" and not entry["rc_flag"]:
            reason = "DATE_AND_TYPE_COMPATIBLE"
        else:
            reason = "TYPE_NOT_SUPPORTED"
        if reason == "DATE_AND_TYPE_COMPATIBLE":
            compatible += Decimal(entry["unused_valid_tonnes"])
        certificates.append({**entry, "preview_reason": reason})

    return {"pibo_id": pibo.pibo_id, "category": history.category,
            "source_fy_start_year": source_year, "next_fy_start_year": next_year,
            "next_fy_number": next_fy_number, "inventory_date": record["unused_inventory_date"],
            "report_status": "PROVISIONAL_PREVIEW_ONLY", "not_live_availability": True,
            "next_recycling_target": target, "carry_forward_limit": cap,
            "snapshot_date_type_compatible_tonnes": compatible,
            "max_under_cap_before_other_rules": min(compatible, cap),
            "certificates": certificates}
