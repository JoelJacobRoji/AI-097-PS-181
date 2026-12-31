"""Check FY numbers against the allocations already recorded for a PIBO."""


def validate_fy_number(pibo_id, fy_start_year, fy_number, allocation_states):
    """Require one FY-number step for each financial year since an allocation."""
    if type(fy_start_year) is not int or fy_start_year < 1:
        raise ValueError("Financial year start must be a positive year")
    if type(fy_number) is not int or fy_number < 1:
        raise ValueError("Financial year number must be a positive whole number")
    for (other_pibo, other_year, _), state in allocation_states.items():
        if other_pibo != pibo_id:
            continue
        expected = state["fy_number"] + fy_start_year - other_year
        if fy_number != expected:
            raise ValueError("FY number must match existing allocations and advance by one per financial year")
