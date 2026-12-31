"""Limited, provisional payment and recycling shortfall fulfilment."""

from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_DOWN

from certificate_management.lifecycle import record_application
from src.compliance.refunds import calculate_full_shortfall_refund
from src.compliance.shortfalls import _applied_tonnes


def _check_event(history, year, on_date, allocation_states):
    if type(year) is not int or year not in history.records:
        raise ValueError("No closed recycling year exists for this FY")
    if type(on_date) is not date or on_date < date(year + 1, 3, 31):
        raise ValueError("Event date must be on or after the year-end close")
    if any(pibo_id == history.pibo_id and state["last_date"] > on_date
           for (pibo_id, _, _), state in allocation_states.items()):
        raise ValueError("PIBO events must be processed in date order")
    return history.records[year], allocation_states[(history.pibo_id, year, history.category)]


def record_ec_payment(history, year, on_date, amount, allocation_states):
    """Record a simulated payment, up to the closed year's EC payable."""
    record, state = _check_event(history, year, on_date, allocation_states)
    if not isinstance(amount, (str, Decimal)):
        raise ValueError("Payment must be a decimal string or Decimal")
    try:
        payment = Decimal(amount)
    except InvalidOperation as exc:
        raise ValueError("Payment must be a valid decimal number") from exc
    if not payment.is_finite() or payment <= 0:
        raise ValueError("Payment must be finite and positive")
    if payment + record["ec_paid"] > record["ec_payable"]:
        raise ValueError("Payment cannot exceed EC payable")
    record["ec_paid"] += payment
    record["payments"].append({"amount": str(payment), "paid_on": on_date.isoformat()})
    state["last_date"] = on_date
    return history.get_report(year)


def _plan_fulfilment(history, year, on_date, certificates, needed):
    """Plan the requested fulfilment without changing certificate balances."""
    fy_end = date(year + 1, 3, 31)
    if on_date <= fy_end:
        raise ValueError("Fulfilment must occur after the shortfall FY ends")
    current_fy = on_date.year if on_date.month >= 4 else on_date.year - 1
    record = history.records[year]
    eol_remaining = Decimal("0.000")
    if history.category == "III":
        eol_limit = (record["target"] * Decimal("0.40")).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
        later_eol = sum((Decimal(entry["tonnes"]) for entry in
                         record["backfill_applications"] + record["deferred_applications"]
                         if entry["certificate_type"] == "EOL"), Decimal("0.000"))
        eol_remaining = max(Decimal("0.000"), eol_limit - record["eol_applied"] - later_eol)
    candidates = []
    for cert in certificates.values():
        generated_fy = cert.generation_date.year if cert.generation_date.month >= 4 else cert.generation_date.year - 1
        if (cert.owner_id == history.pibo_id and cert.category == history.category
                and (cert.certificate_type == "RECYCLING"
                     or (history.category == "III" and cert.certificate_type == "EOL" and not cert.rc_flag))
                and cert.status in ("TRANSFERRED", "APPLIED")
                and (history.category != "I" or not cert.rc_flag)
                and cert.generation_date > fy_end and generated_fy == current_fy
                and cert.last_event_date <= on_date and cert.is_date_and_capacity_valid(on_date)
                and cert.valid_tonnes > cert.applied_tonnes):
            candidates.append(cert)
    candidates.sort(key=lambda cert: (cert.expiry_date(), cert.generation_date,
                                      2 if cert.certificate_type == "EOL" else (0 if cert.rc_flag else 1),
                                      cert.certificate_id))
    plan = []
    # Stage checks with the plan so a failed request leaves no audit entries.
    checks = []
    for cert in candidates:
        amount = min(needed, cert.valid_tonnes - cert.applied_tonnes)
        if cert.certificate_type == "EOL":
            checks.append({"rule_id": "BR-03", "event": "EOL_LIMIT_CHECK", "outcome": "CHECKED",
                           "on_date": on_date.isoformat(), "certificate_id": cert.certificate_id})
            amount = min(amount, eol_remaining)
        if amount > 0:
            plan.append((cert, amount))
            needed -= amount
            if cert.certificate_type == "EOL":
                eol_remaining -= amount
        if needed == 0:
            break
    if needed > 0:
        raise ValueError("Insufficient eligible certificates for requested fulfilment")
    return plan, checks


def _apply_fulfilment(plan, on_date, applications):
    for cert, amount in plan:
        record_application(cert, amount, on_date)
        applications.append({"certificate_id": cert.certificate_id,
            "source_category": cert.category, "certificate_type": cert.certificate_type,
            "rc_flag": cert.rc_flag, "tonnes": str(amount), "applied_on": on_date.isoformat()})


def _requested_amount(remaining, requested_tonnes):
    if requested_tonnes is None:
        return remaining
    amount = _applied_tonnes(requested_tonnes)
    if amount <= 0:
        raise ValueError("Requested fulfilment tonnes must be positive")
    if amount > remaining:
        raise ValueError("Requested fulfilment tonnes cannot exceed the remaining shortfall")
    return amount


def backfill_recycling(history, year, on_date, certificates, allocation_states, requested_tonnes=None):
    """Fulfil some or all of a supported paid recycling shortfall.

    All eligibility checks and refund calculation happen before any tonnes
    are changed. A refund is calculated only after full fulfilment, using the
    completion date as a provisional interpretation. Category III EOL may
    fulfil the old obligation within its remaining 40% EOL limit. Prior-FY
    certificates are unsupported.
    """
    record, state = _check_event(history, year, on_date, allocation_states)
    if history.category not in ("I", "II", "III"):
        raise ValueError("Back-fulfilment currently supports categories I, II and III only")
    if record["remaining_shortfall"] <= 0:
        raise ValueError("There is no remaining shortfall to back-fulfil")
    if record["ec_payable"] <= 0 or record["ec_paid"] != record["ec_payable"]:
        raise ValueError("Full EC payment must be recorded before back-fulfilment")
    amount = _requested_amount(record["remaining_shortfall"], requested_tonnes)
    completes_shortfall = amount == record["remaining_shortfall"]
    refund = (calculate_full_shortfall_refund(record["ec_paid"], date(year + 1, 3, 31), on_date)
              if completes_shortfall else None)
    plan, checks = _plan_fulfilment(history, year, on_date, certificates, amount)
    _apply_fulfilment(plan, on_date, record["backfill_applications"])
    record["backfilled_tonnes"] += amount
    record["remaining_shortfall"] -= amount
    if completes_shortfall:
        record["remaining_shortfall"] = Decimal("0")
        record["refund_due_unrounded"] = refund
        record["refunds_status"] = "PROVISIONAL_FULL_ONLY"
        record["backfill_completed_on"] = on_date.isoformat()
        event, outcome = "FULL_BACKFILL_REFUND", "CALCULATED"
    else:
        record["refunds_status"] = "PENDING_FULL_FULFILMENT"
        event, outcome = "PARTIAL_BACKFILL", "RECORDED_NO_REFUND"
    record["rule_evaluations"].extend(checks)
    record["rule_evaluations"].append({"rule_id": "BR-11", "event": event,
                                       "outcome": outcome, "on_date": on_date.isoformat()})
    state["last_date"] = on_date
    return history.get_report(year)


def fulfil_deferred_recycling(history, year, on_date, certificates, allocation_states, requested_tonnes=None):
    """Fulfil some or all of a deferred shortfall with eligible later certificates.

    The permitted certificates and partial-fulfilment handling are provisional.
    The assignment does not specify a fulfilment deadline for deferrals here.
    """
    record, state = _check_event(history, year, on_date, allocation_states)
    if not record["deferred"]:
        raise ValueError("Only a deferred recycling shortfall can use this operation")
    if record["remaining_shortfall"] <= 0:
        raise ValueError("There is no remaining deferred shortfall")
    amount = _requested_amount(record["remaining_shortfall"], requested_tonnes)
    plan, checks = _plan_fulfilment(history, year, on_date, certificates, amount)
    _apply_fulfilment(plan, on_date, record["deferred_applications"])
    record["deferred_fulfilled_tonnes"] += amount
    record["remaining_shortfall"] -= amount
    if record["remaining_shortfall"] == 0:
        record["remaining_shortfall"] = Decimal("0")
        record["deferred_fulfilled_on"] = on_date.isoformat()
        outcome = "FULLY_FULFILLED"
    else:
        outcome = "PARTIALLY_FULFILLED"
    record["rule_evaluations"].extend(checks)
    record["rule_evaluations"].append({"rule_id": "BR-09", "event": "DEFERRED_FULFILMENT",
                                       "outcome": outcome, "on_date": on_date.isoformat()})
    state["last_date"] = on_date
    return history.get_report(year)
