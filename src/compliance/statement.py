"""Read-only PIBO/FY reporting over the team's provisional command format."""

from copy import deepcopy
from datetime import date
from decimal import Decimal

from src.compliance.carry_forward_preview import preview_carry_forward
from src.compliance.carry_forward_reconciliation import reconcile_carry_forward
from src.compliance.company_overview import get_company_overview
from src.compliance.obligations import calculate_category_obligations
from src.compliance.recycled_content import calculate_recycled_content_obligation
from src.compliance.recycling_targets import calculate_targets
from src.compliance.target_base import calculate_target_base


class ApplicationJournal:
    """Keep command order across categories, even on the same calendar date."""

    def __init__(self):
        self.entries = {}
        self.counts = {}

    def record(self, command, result, states, line):
        action = command["command"]
        if action.startswith("ALLOCATE_CATEGORY_"):
            category = result["category"]
            key = (result["pibo_id"], result["fy_start_year"], category)
            source = "applications"
            rows = states[key][source]
        elif action in ("BACKFILL_RECYCLING_SHORTFALL", "FULFIL_DEFERRED_RECYCLING"):
            category = command["category"]
            key = (command["pibo_id"], command["fy_start_year"], category)
            source = ("backfill_applications" if action == "BACKFILL_RECYCLING_SHORTFALL"
                      else "deferred_applications")
            rows = result[source]
        else:
            return

        # Reports hold cumulative lists. Append just the new suffix once.
        start = self.counts.get((key, source), 0)
        entries = self.entries.setdefault(key[:2], [])
        for row in rows[start:]:
            entry = {**row, "category": category, "command_line": line}
            if source == "backfill_applications":
                entry["purpose"] = "BACKFILL"
            elif source == "deferred_applications":
                entry["purpose"] = "DEFERRED_FULFILMENT"
            entries.append(entry)
        self.counts[key, source] = len(rows)


def _targets(pibo, year, number, category):
    """Keep independently calculable targets visible when input is incomplete."""
    previous = sorted(y for y, cat in pibo.quantities if cat == category and y < year)
    current = pibo.get_quantity(year, category)
    targets = {}
    rules = set()
    if previous:
        if category == "I" and current is None:
            # The combined calculator requires current RC input. Reuse its BR-01/02 helpers.
            years = previous[-2:] if previous[-2:] == [year - 2, year - 1] else previous[-1:]
            base = calculate_target_base([pibo.get_quantity(y, category) for y in years])
            values = calculate_targets(base, category, number)
        else:
            values = calculate_category_obligations(pibo, year, number, category)
            base = values["target_base"]
        targets["target_base"] = str(base)
        kind = "composting" if category == "IV" else "recycling"
        targets[kind + "_target"] = str(values[kind])
        rules.update(("BR-01", "BR-02"))
    if category == "I" and current is not None:
        targets["rc_target"] = str(calculate_recycled_content_obligation(current))
        rules.add("BR-04")
    return targets, rules


def _certificate_rules(pibo_id, year, certificates, applications):
    """Include purchases in this FY and the provenance of applied certificates."""
    used = {row["certificate_id"]: row["applied_on"] for row in applications}
    start = date(year, 4, 1).isoformat()
    end = date(year + 1, 3, 31).isoformat()
    evidence = {}
    for cert_id in sorted(certificates):
        cert = certificates[cert_id]
        if cert.owner_id != pibo_id:
            continue
        events = cert.rule_evaluations
        purchases = [row["on_date"] for row in events
                     if row["event"] in ("WHOLE_CERTIFICATE_TRANSFER", "PARTIAL_CERTIFICATE_TRANSFER")
                     and start <= row["on_date"] <= end]
        # An owned certificate can expire in a year with no purchase or use.
        ids = {event["rule_id"] for event in events
               if event["event"] == "EXPIRY_TRANSITION" and start <= event["on_date"] <= end}
        if cert_id in used or purchases:
            through = max(purchases + [used.get(cert_id, "")])
            ids.update(event["rule_id"] for event in events if event["on_date"] <= through)
        if ids:
            evidence[cert_id] = sorted(ids)
    return evidence


def _year_end_status(category, status, targets, report):
    """Keep the existing allocation status separate from year-end readiness."""
    if category == "IV":
        return "UNRESOLVED"
    if status == "CLOSED":
        return "CLOSED"
    if category == "I" and "recycling_target" in targets and "rc_target" not in targets:
        return "MISSING_RC_INPUT"
    if not report:
        return status
    if category == "I" and Decimal(report["rc_shortfall"]) > 0:
        return "OPEN_RC_SHORTFALL"
    return "OPEN"


def _carry_preview(pibo, history, year, number, states):
    """Describe a snapshot, never current availability or verified surplus."""
    try:
        preview = preview_carry_forward(pibo, history, year, number + 1, states)
    except ValueError as exc:
        return {"status": "UNAVAILABLE", "reason": str(exc), "eligibility_status": "NOT_VERIFIED"}
    return {
        "status": "PROVISIONAL_UPPER_BOUND", "eligibility_status": "NOT_VERIFIED",
        "next_fy_start_year": preview["next_fy_start_year"],
        "next_recycling_target": str(preview["next_recycling_target"]),
        "compatible_tonnes": str(preview["snapshot_date_type_compatible_tonnes"]),
        "limit": str(preview["carry_forward_limit"]),
        "max_tonnes": str(preview["max_under_cap_before_other_rules"]),
    }


def compliance_statement(pibo, year, number, states, histories, certificates, journal):
    """Report known results without allocating stock, closing years or assuming zero."""
    overview = get_company_overview(pibo, year, number, states, histories)
    applications = deepcopy(journal.entries.get((pibo.pibo_id, year), []))
    evidence = _certificate_rules(pibo.pibo_id, year, certificates, applications)
    all_rules = {rule for ids in evidence.values() for rule in ids}
    review = reconcile_carry_forward(pibo.pibo_id, year, states, histories)
    limits = {check["category"]: check["carry_limit"] for check in review["cap_checks"]}
    # Keep the ordered journal as the only statement list of applications.
    carry_review = {key: review[key] for key in ("source_fy_start_year", "review_status", "eligibility_status")}
    carry_review["certificates"] = [
        {key: value for key, value in item.items() if key != "applications"}
        for item in review["certificates"]
    ]
    categories = {}
    for category, section in overview["categories"].items():
        report = section.get("report", {})
        targets, rules = _targets(pibo, year, number, category)
        trace = report.get("rule_evaluations", [])
        rules.update(row["rule_id"] for row in trace)
        status = section["status"]
        if report.get("unused_inventory_status") == "CAPTURED_PROVISIONAL":
            rules.add("BR-09")
        all_rules.update(rules)
        if not report and category != "IV":
            status = "NO_ALLOCATION" if targets else "NO_QUANTITY_HISTORY"
        row = {"status": status, **targets, "rule_ids": sorted(rules),
               "rule_evaluations": trace}
        row["year_end_status"] = _year_end_status(category, status, targets, report)
        if category in limits:
            row["carry_forward_limit"] = limits[category]
        if category == "IV":
            row["fulfilment_status"] = "UNRESOLVED"
        if report:
            row["recycling_applied"] = report.get("recycling_applied", report.get("applied"))
            row["recycling_shortfall"] = report.get("recycling_shortfall", report.get("shortfall"))
        for field in ("rc_applied", "rc_shortfall", "carry_forward_applied", "eol_applied",
                      "cross_category_applied", "deferral_status", "ec_payable", "ec_paid",
                      "ec_outstanding", "payment_status", "remaining_shortfall", "backfilled_tonnes",
                      "deferred_fulfilled_tonnes", "refund_due_unrounded", "refunds_status",
                      "unused_inventory_status", "unused_inventory_date", "unused_valid_tonnes_total", "unused_certificates",
                      "carry_forward_surplus_status"):
            if field in report:
                row[field] = report[field]
        if report.get("unused_inventory_status") == "CAPTURED_PROVISIONAL" and year < 9998:
            row["carry_out_preview"] = _carry_preview(
                pibo, histories[(pibo.pibo_id, category)], year, number, states)
        if category == "III" and status == "CLOSED":
            # Preserve eol_applied at close. Only positive recorded applications count.
            later = report["backfill_applications"] + report["deferred_applications"]
            eol = sum((Decimal(item["tonnes"]) for item in later
                       if item["certificate_type"] == "EOL"), Decimal("0.000"))
            row["historical_eol_applied"] = str(eol)
            row["total_eol_applied"] = str(Decimal(row["eol_applied"]) + eol)
        categories[category] = row

    # Only aggregate closed categories. Gross EC and unrounded refunds stay separate.
    closed = [cat for cat, row in categories.items() if row["status"] == "CLOSED"]
    totals = {"categories": closed}
    if closed:
        for field in ("ec_payable", "ec_paid", "ec_outstanding"):
            totals[field] = str(sum(Decimal(categories[cat][field]) for cat in closed))
        refunds = [categories[cat]["refund_due_unrounded"] for cat in closed
                   if categories[cat]["refund_due_unrounded"] is not None]
        totals["calculated_refunds_unrounded"] = str(sum(map(Decimal, refunds))) if refunds else None

    return {"pibo_id": pibo.pibo_id, "name": pibo.name, "fy_start_year": year, "fy_number": number,
            "report_status": "PROVISIONAL", "categories": categories,
            "applications": applications, "closed_totals": totals, "carry_forward_review": carry_review,
            "certificate_rule_ids": evidence, "rule_ids": sorted(all_rules)}
