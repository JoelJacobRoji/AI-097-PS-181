"""A limited, traceable Category II recycling allocation flow."""

from datetime import date
from decimal import Decimal

from src.compliance.obligations import calculate_category_obligations


def allocate_category_ii(pibo, certificates, fy_start_year, fy_number, on_date, allocation_states):
    """Allocate current-FY Category II recycling certificates to one PIBO.

    The caller supplies all certificate records and a shared in-memory state
    for the command-file run. Carry-forward, Category I substitution and
    other categories are intentionally outside this provisional slice.
    """
    if type(on_date) is not date:
        raise ValueError("Allocation date must be a date")
    actual_fy = on_date.year if on_date.month >= 4 else on_date.year - 1
    if type(fy_start_year) is not int or actual_fy != fy_start_year:
        raise ValueError("Allocation date must be within the requested FY")

    obligations = calculate_category_obligations(pibo, fy_start_year, fy_number, "II")
    target = obligations["recycling"]
    key = (pibo.pibo_id, fy_start_year, "II")
    state = allocation_states.get(key)
    if state is None:
        state = {"target": target, "fy_number": fy_number,
                 "total_applied": Decimal("0.000"), "last_date": on_date}
    else:
        if state["fy_number"] != fy_number or state["target"] != target:
            raise ValueError("The recorded obligation must not change after allocation")
        if on_date < state["last_date"]:
            raise ValueError("Allocations for this obligation must be in date order")

    candidates = []
    for certificate in certificates.values():
        generated_fy = (certificate.generation_date.year if certificate.generation_date.month >= 4
                        else certificate.generation_date.year - 1)
        remaining = certificate.valid_tonnes - certificate.applied_tonnes
        if (certificate.owner_id == pibo.pibo_id
                and certificate.category == "II"
                and certificate.certificate_type == "RECYCLING"
                and certificate.status in ("TRANSFERRED", "APPLIED")
                and generated_fy == fy_start_year
                and certificate.last_event_date <= on_date
                and certificate.is_date_and_capacity_valid(on_date)
                and remaining > 0):
            candidates.append(certificate)

    candidates.sort(key=lambda cert: (cert.expiry_date(), cert.generation_date,
                                      0 if cert.rc_flag else 1, cert.certificate_id))
    needed = target - state["total_applied"]
    newly_applied = []
    for certificate in candidates:
        if needed <= 0:
            break
        remaining = certificate.valid_tonnes - certificate.applied_tonnes
        applied = min(remaining, needed)
        certificate.applied_tonnes += applied
        certificate.status = "APPLIED"
        certificate.last_event_date = on_date
        state["total_applied"] += applied
        needed -= applied
        newly_applied.append({"certificate_id": certificate.certificate_id, "tonnes": str(applied)})

    state["last_date"] = on_date
    allocation_states[key] = state
    return {"pibo_id": pibo.pibo_id, "fy_start_year": fy_start_year, "category": "II",
            "recycling_target": str(target), "newly_applied": newly_applied,
            "total_applied": str(state["total_applied"]),
            "recycling_shortfall": str(target - state["total_applied"])}
