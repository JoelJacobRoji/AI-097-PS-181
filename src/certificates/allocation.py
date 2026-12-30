"""Limited, traceable Category I, II and III allocation flows."""

from datetime import date
from decimal import Decimal, ROUND_DOWN

from src.compliance.obligations import calculate_category_obligations
from src.compliance.fy_numbering import validate_fy_number


def _allocation_order(certificate):
    """BR-08: rank eligible certificates within one allocation pass."""
    if certificate.certificate_type == "EOL":
        priority = 2
    elif certificate.rc_flag:
        priority = 0
    else:
        priority = 1

    return (certificate.expiry_date(), certificate.generation_date,
            priority, certificate.certificate_id)


def _own_category_candidates(certificates, pibo_id, category, fy_start_year, on_date):
    """Trace BR-03 exclusions only for otherwise usable own-category records."""
    candidates = []
    rejected = []
    for certificate in certificates.values():
        generated_fy = (certificate.generation_date.year if certificate.generation_date.month >= 4
                        else certificate.generation_date.year - 1)
        remaining = certificate.valid_tonnes - certificate.applied_tonnes
        if (certificate.owner_id == pibo_id
                and certificate.category == category
                and certificate.status in ("TRANSFERRED", "APPLIED")
                and generated_fy in (fy_start_year - 1, fy_start_year)
                and certificate.last_event_date <= on_date
                and certificate.is_date_and_capacity_valid(on_date)
                and remaining > 0):
            if certificate.certificate_type == "RECYCLING":
                candidates.append(certificate)
            elif certificate.certificate_type == "EOL":
                if category != "III":
                    rejected.append(certificate.certificate_id)
                elif not certificate.rc_flag:
                    # RC-flagged EOL is unresolved for Category III.
                    candidates.append(certificate)

    exclusions = [{"rule_id": "BR-03", "event": "EOL_CATEGORY_FILTER",
                   "outcome": "REJECTED", "on_date": on_date.isoformat(),
                   "certificate_id": cert_id} for cert_id in sorted(rejected)]
    return candidates, exclusions


def _record_application(state, certificate, amount, purpose, carried, on_date):
    """Keep an ordered record of each amount actually applied."""
    state["applications"].append({
        "certificate_id": certificate.certificate_id,
        "source_category": certificate.category,
        "certificate_type": certificate.certificate_type,
        "rc_flag": certificate.rc_flag,
        "purpose": purpose,
        "tonnes": str(amount),
        "carried_forward": carried,
        "applied_on": on_date.isoformat(),
    })


def _check_other_allocations(pibo_id, fy_start_year, fy_number, on_date, allocation_states):
    """Avoid applying the same PIBO's certificates backwards through time."""
    for (other_pibo, other_fy, _), state in allocation_states.items():
        if other_pibo != pibo_id:
            continue
        if on_date < state["last_date"]:
            raise ValueError("Allocations for a PIBO must be in date order")
    validate_fy_number(pibo_id, fy_start_year, fy_number, allocation_states)


def allocate_category_i(pibo, certificates, fy_start_year, fy_number, on_date, allocation_states):
    """Apply Category I recycling certificates to RC first.

    Transferred current- and previous-FY certificates are handled. The shared
    carry-forward cap for RC and recycling is a provisional interpretation.
    """
    if type(on_date) is not date:
        raise ValueError("Allocation date must be a date")
    actual_fy = on_date.year if on_date.month >= 4 else on_date.year - 1
    if type(fy_start_year) is not int or actual_fy != fy_start_year:
        raise ValueError("Allocation date must be within the requested FY")
    _check_other_allocations(pibo.pibo_id, fy_start_year, fy_number, on_date, allocation_states)

    obligations = calculate_category_obligations(pibo, fy_start_year, fy_number, "I")
    rc_target = obligations["recycled_content"]
    recycling_target = obligations["recycling"]
    carry_limit = (recycling_target * Decimal("0.10")).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    key = (pibo.pibo_id, fy_start_year, "I")
    state = allocation_states.get(key)
    if state is None:
        state = {"rc_target": rc_target, "recycling_target": recycling_target,
                 "fy_number": fy_number, "rc_applied": Decimal("0.000"),
                 "recycling_applied": Decimal("0.000"), "carried_applied": Decimal("0.000"),
                 "last_date": on_date, "applications": [], "rule_evaluations": []}
    else:
        if state.get("closed", False):
            raise ValueError("This recycling year is already closed")
        if (state["fy_number"] != fy_number or state["rc_target"] != rc_target
                or state["recycling_target"] != recycling_target):
            raise ValueError("The recorded obligations must not change after allocation")
        if on_date < state["last_date"]:
            raise ValueError("Allocations for this obligation must be in date order")

    candidates, exclusions = _own_category_candidates(
        certificates, pibo.pibo_id, "I", fy_start_year, on_date)
    candidates.sort(key=_allocation_order)

    trace = [{"rule_id": "BR-01", "event": "TARGET_BASE_CALCULATION", "outcome": "CALCULATED",
              "on_date": on_date.isoformat(), "target_base": str(obligations["target_base"])},
             {"rule_id": "BR-02", "event": "RECYCLING_TARGET_CALCULATION", "outcome": "CALCULATED",
              "on_date": on_date.isoformat(), "target": str(recycling_target)},
             {"rule_id": "BR-04", "event": "RC_TARGET_CALCULATION", "outcome": "CALCULATED",
              "on_date": on_date.isoformat(), "target": str(rc_target)},
             {"rule_id": "BR-07", "event": "CATEGORY_FILTER", "outcome": "COMPLETED",
              "on_date": on_date.isoformat()}]
    trace.extend(exclusions)
    trace.append({"rule_id": "BR-08", "event": "ORDER_OWN_CATEGORY", "outcome": "COMPLETED",
                  "on_date": on_date.isoformat()})

    newly_applied = []

    def is_carried(certificate):
        generated = certificate.generation_date
        generated_fy = generated.year if generated.month >= 4 else generated.year - 1
        return generated_fy == fy_start_year - 1

    def available_within_cap(certificate, purpose):
        available = certificate.valid_tonnes - certificate.applied_tonnes
        if is_carried(certificate):
            trace.append({"rule_id": "BR-09", "event": "CARRY_FORWARD_LIMIT_CHECK", "outcome": "CHECKED",
                          "on_date": on_date.isoformat(), "certificate_id": certificate.certificate_id,
                          "purpose": purpose})
            available = min(available, carry_limit - state["carried_applied"])
        return available

    def apply(certificate, amount, purpose):
        certificate.applied_tonnes += amount
        certificate.status = "APPLIED"
        certificate.last_event_date = on_date
        state[purpose + "_applied"] += amount
        if is_carried(certificate):
            state["carried_applied"] += amount
        _record_application(state, certificate, amount, purpose.upper(), is_carried(certificate), on_date)
        newly_applied.append({"certificate_id": certificate.certificate_id,
                              "purpose": purpose.upper(), "tonnes": str(amount)})

    # BR-04: RC-flagged quantities must meet the RC obligation first.
    for certificate in candidates:
        needed = rc_target - state["rc_applied"]
        if needed <= 0:
            break
        if certificate.rc_flag:
            available = available_within_cap(certificate, "RC")
            amount = min(available, needed)
            if amount > 0:
                apply(certificate, amount, "rc")

    trace.append({"rule_id": "BR-04", "event": "RC_FIRST_PASS",
                  "outcome": "SATISFIED" if state["rc_applied"] >= rc_target else "UNMET",
                  "on_date": on_date.isoformat()})

    # Only unused tonnes remain available for the recycling obligation.
    for certificate in candidates:
        needed = recycling_target - state["recycling_applied"]
        if needed <= 0:
            break
        # The RC pass may have consumed the entire valid balance.
        if certificate.applied_tonnes >= certificate.valid_tonnes:
            continue
        if certificate.rc_flag and state["rc_applied"] < rc_target:
            trace.append({"rule_id": "BR-04", "event": "RC_RECYCLING_SKIPPED", "outcome": "UNMET_RC",
                          "on_date": on_date.isoformat(), "certificate_id": certificate.certificate_id})
            continue
        available = available_within_cap(certificate, "RECYCLING")
        amount = min(available, needed)
        if amount > 0:
            apply(certificate, amount, "recycling")

    state["rule_evaluations"].extend(trace)
    state["last_allocation_date"] = on_date
    state["last_date"] = on_date
    allocation_states[key] = state
    return {"pibo_id": pibo.pibo_id, "fy_start_year": fy_start_year, "category": "I",
            "rc_target": str(rc_target), "rc_applied": str(state["rc_applied"]),
            "rc_shortfall": str(rc_target - state["rc_applied"]),
            "recycling_target": str(recycling_target),
            "recycling_applied": str(state["recycling_applied"]),
            "recycling_shortfall": str(recycling_target - state["recycling_applied"]),
            "carry_forward_limit": str(carry_limit),
            "carry_forward_applied": str(state["carried_applied"]),
            "newly_applied": newly_applied}


def allocate_category_ii(pibo, certificates, fy_start_year, fy_number, on_date, allocation_states):
    """Allocate Category II recycling certificates to one PIBO.

    The caller supplies all certificate records and a shared in-memory state
    for the command-file run. Category I substitution is capped at 10% of
    the Category II target. Prior-FY own-category use is capped at 10%.
    """
    return _allocate_recycling(pibo, certificates, fy_start_year, fy_number,
                               on_date, allocation_states, "II")


def allocate_category_iii(pibo, certificates, fy_start_year, fy_number, on_date, allocation_states):
    """Allocate Category III recycling and EOL within carry-forward and EOL caps."""
    return _allocate_recycling(pibo, certificates, fy_start_year, fy_number,
                               on_date, allocation_states, "III")


def _allocate_recycling(pibo, certificates, fy_start_year, fy_number, on_date, allocation_states, category):
    if type(on_date) is not date:
        raise ValueError("Allocation date must be a date")
    actual_fy = on_date.year if on_date.month >= 4 else on_date.year - 1
    if type(fy_start_year) is not int or actual_fy != fy_start_year:
        raise ValueError("Allocation date must be within the requested FY")
    _check_other_allocations(pibo.pibo_id, fy_start_year, fy_number, on_date, allocation_states)

    obligations = calculate_category_obligations(pibo, fy_start_year, fy_number, category)
    target = obligations["recycling"]
    key = (pibo.pibo_id, fy_start_year, category)
    state = allocation_states.get(key)
    if state is None:
        state = {"target": target, "fy_number": fy_number,
                 "total_applied": Decimal("0.000"), "eol_applied": Decimal("0.000"),
                 "carried_applied": Decimal("0.000"),
                 "cross_applied": Decimal("0.000"),
                 "last_date": on_date, "applications": [], "rule_evaluations": []}
    else:
        if state.get("closed", False):
            raise ValueError("This recycling year is already closed")
        if state["fy_number"] != fy_number or state["target"] != target:
            raise ValueError("The recorded obligation must not change after allocation")
        if on_date < state["last_date"]:
            raise ValueError("Allocations for this obligation must be in date order")

    # Flooring is provisional and prevents applying more than the exact 40%
    # cap when the cap falls between quantities representable to 0.001 t.
    eol_limit = (target * Decimal("0.40")).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    # As with the EOL cap, flooring to kg precision is provisional.
    carry_limit = (target * Decimal("0.10")).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    candidates, exclusions = _own_category_candidates(
        certificates, pibo.pibo_id, category, fy_start_year, on_date)

    trace = [{"rule_id": "BR-01", "event": "TARGET_BASE_CALCULATION", "outcome": "CALCULATED",
              "on_date": on_date.isoformat(), "target_base": str(obligations["target_base"])},
             {"rule_id": "BR-02", "event": "RECYCLING_TARGET_CALCULATION", "outcome": "CALCULATED",
              "on_date": on_date.isoformat(), "target": str(target)},
             {"rule_id": "BR-07", "event": "CATEGORY_FILTER", "outcome": "COMPLETED",
              "on_date": on_date.isoformat()}]
    trace.extend(exclusions)
    candidates.sort(key=_allocation_order)
    trace.append({"rule_id": "BR-08", "event": "ORDER_OWN_CATEGORY", "outcome": "COMPLETED",
                  "on_date": on_date.isoformat()})
    needed = target - state["total_applied"]
    newly_applied = []
    for certificate in candidates:
        if needed <= 0:
            break
        remaining = certificate.valid_tonnes - certificate.applied_tonnes
        applied = min(remaining, needed)
        generated_fy = (certificate.generation_date.year if certificate.generation_date.month >= 4
                        else certificate.generation_date.year - 1)
        carried = generated_fy == fy_start_year - 1
        if carried:
            trace.append({"rule_id": "BR-09", "event": "CARRY_FORWARD_LIMIT_CHECK", "outcome": "CHECKED",
                          "on_date": on_date.isoformat(), "certificate_id": certificate.certificate_id})
            applied = min(applied, carry_limit - state["carried_applied"])
        if certificate.certificate_type == "EOL":
            trace.append({"rule_id": "BR-03", "event": "EOL_LIMIT_CHECK", "outcome": "CHECKED",
                          "on_date": on_date.isoformat(), "certificate_id": certificate.certificate_id})
            applied = min(applied, eol_limit - state["eol_applied"])
        if applied <= 0:
            continue
        certificate.applied_tonnes += applied
        certificate.status = "APPLIED"
        certificate.last_event_date = on_date
        state["total_applied"] += applied
        if carried:
            state["carried_applied"] += applied
        if certificate.certificate_type == "EOL":
            state["eol_applied"] += applied
        _record_application(state, certificate, applied, "RECYCLING", carried, on_date)
        needed -= applied
        newly_applied.append({"certificate_id": certificate.certificate_id, "tonnes": str(applied)})

    # BR-07: conservatively require Category II candidates to be exhausted,
    # even when an unused carried portion cannot count because of the cap.
    cross_limit = (target * Decimal("0.10")).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
    category_ii_exhausted = all(cert.valid_tonnes == cert.applied_tonnes for cert in candidates)
    if (category == "II" and needed > 0 and category_ii_exhausted
            and state["cross_applied"] < cross_limit):
        trace.append({"rule_id": "BR-07", "event": "CROSS_CATEGORY_SELECTION", "outcome": "COMPLETED",
                      "on_date": on_date.isoformat()})
        category_i_state = allocation_states.get((pibo.pibo_id, fy_start_year, "I"))
        rc_first_satisfied = (category_i_state is not None
                              and category_i_state["rc_applied"] >= category_i_state["rc_target"])
        cross_candidates = []
        for certificate in certificates.values():
            generated_fy = (certificate.generation_date.year if certificate.generation_date.month >= 4
                            else certificate.generation_date.year - 1)
            remaining = certificate.valid_tonnes - certificate.applied_tonnes
            if (certificate.owner_id == pibo.pibo_id
                    and certificate.category == "I"
                    and certificate.certificate_type == "RECYCLING"
                    and certificate.status in ("TRANSFERRED", "APPLIED")
                    and generated_fy in (fy_start_year - 1, fy_start_year)
                    and certificate.last_event_date <= on_date
                    and certificate.is_date_and_capacity_valid(on_date)
                    and (not certificate.rc_flag or rc_first_satisfied)
                    and remaining > 0):
                cross_candidates.append(certificate)
        cross_candidates.sort(key=_allocation_order)
        trace.append({"rule_id": "BR-08", "event": "ORDER_CROSS_CATEGORY", "outcome": "COMPLETED",
                      "on_date": on_date.isoformat()})
        for certificate in cross_candidates:
            allowance = cross_limit - state["cross_applied"]
            if needed <= 0 or allowance <= 0:
                break
            available = certificate.valid_tonnes - certificate.applied_tonnes
            applied = min(available, needed, allowance)
            generated_fy = (certificate.generation_date.year if certificate.generation_date.month >= 4
                            else certificate.generation_date.year - 1)
            carried = generated_fy == fy_start_year - 1
            if carried:
                trace.append({"rule_id": "BR-09", "event": "CARRY_FORWARD_LIMIT_CHECK", "outcome": "CHECKED",
                              "on_date": on_date.isoformat(), "certificate_id": certificate.certificate_id})
                applied = min(applied, carry_limit - state["carried_applied"])
            if applied <= 0:
                continue
            certificate.applied_tonnes += applied
            certificate.status = "APPLIED"
            certificate.last_event_date = on_date
            state["total_applied"] += applied
            state["cross_applied"] += applied
            if carried:
                state["carried_applied"] += applied
            _record_application(state, certificate, applied, "RECYCLING", carried, on_date)
            needed -= applied
            newly_applied.append({"certificate_id": certificate.certificate_id,
                                  "tonnes": str(applied), "source_category": "I"})

    # Explain BR-07 restrictions even if this call never entered the second pass.
    if category == "II" and needed > 0:
        if not category_ii_exhausted:
            trace.append({"rule_id": "BR-07", "event": "CROSS_CATEGORY_STOP",
                          "outcome": "CATEGORY_II_REMAINING", "on_date": on_date.isoformat()})
        elif state["cross_applied"] >= cross_limit:
            trace.append({"rule_id": "BR-07", "event": "CROSS_CATEGORY_STOP",
                          "outcome": "LIMIT_REACHED", "on_date": on_date.isoformat(),
                          "limit": str(cross_limit), "applied": str(state["cross_applied"])})

    state["rule_evaluations"].extend(trace)
    state["last_date"] = on_date
    allocation_states[key] = state
    result = {"pibo_id": pibo.pibo_id, "fy_start_year": fy_start_year, "category": category,
            "recycling_target": str(target), "newly_applied": newly_applied,
            "total_applied": str(state["total_applied"]),
            "carry_forward_limit": str(carry_limit),
            "carry_forward_applied": str(state["carried_applied"]),
            "recycling_shortfall": str(target - state["total_applied"])}
    if category == "III":
        result["eol_limit"] = str(eol_limit)
        result["eol_applied"] = str(state["eol_applied"])
    else:
        result["cross_category_limit"] = str(cross_limit)
        result["cross_category_applied"] = str(state["cross_applied"])
    return result
