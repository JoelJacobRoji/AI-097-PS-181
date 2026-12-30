"""Compare recorded carry-forward applications with provisional snapshots."""

from datetime import date
from decimal import Decimal, ROUND_DOWN

from src.compliance.carry_forward import carry_forward_limit


def reconcile_carry_forward(pibo_id, fy_start_year, allocation_states, year_histories):
    """Review recorded prior-FY applications without changing the ledger."""
    if type(fy_start_year) is not int or not 2 <= fy_start_year <= 9999:
        raise ValueError("FY start must be a supported year")
    source_year = fy_start_year - 1
    grouped = {}
    cap_checks = []

    for category in ("I", "II", "III"):
        state = allocation_states.get((pibo_id, fy_start_year, category))
        if state is None:
            continue
        target = state["recycling_target"] if category == "I" else state["target"]
        cap = carry_forward_limit(target).quantize(Decimal("0.001"), rounding=ROUND_DOWN)
        carried_entries = [entry for entry in state["applications"] if entry["carried_forward"]]
        recorded = state["carried_applied"]
        logged = sum((Decimal(entry["tonnes"]) for entry in carried_entries), Decimal("0.000"))
        if recorded != logged:
            cap_status = "CARRY_TOTAL_MISMATCH"
        elif recorded > cap:
            cap_status = "OVER_PROVISIONAL_CAP"
        else:
            cap_status = "WITHIN_PROVISIONAL_CAP"
        cap_checks.append({"category": category, "target": str(target), "carry_limit": str(cap),
                           "recorded_carried_tonnes": str(recorded), "logged_carried_tonnes": str(logged),
                           "status": cap_status})

        for entry in carried_entries:
            cert_id = entry["certificate_id"]
            group = grouped.setdefault(cert_id, {"certificate_id": cert_id, "source_categories": set(),
                                                  "applied_tonnes": Decimal("0.000"), "applications": []})
            group["source_categories"].add(entry["source_category"])
            group["applied_tonnes"] += Decimal(entry["tonnes"])
            group["applications"].append({"destination_category": category, "purpose": entry["purpose"],
                                          "tonnes": entry["tonnes"], "applied_on": entry["applied_on"]})

    certificates = []
    for cert_id in sorted(grouped):
        group = grouped[cert_id]
        sources = sorted(group["source_categories"])
        applications = sorted(group["applications"], key=lambda item: (item["applied_on"], item["destination_category"], item["purpose"]))
        recorded_tonnes = None
        snapshot_date = None
        if len(sources) != 1:
            status = "INCONSISTENT_SOURCE_CATEGORY"
        else:
            history = year_histories.get((pibo_id, sources[0]))
            record = history.records.get(source_year) if history is not None else None
            if record is None or record["unused_inventory_status"] != "CAPTURED_PROVISIONAL":
                status = "NO_SOURCE_SNAPSHOT"
            else:
                snapshot_date = record["unused_inventory_date"]
                snapshot = next((item for item in record["unused_certificates"]
                                 if item["certificate_id"] == cert_id), None)
                if snapshot is None:
                    status = "NOT_IN_SOURCE_SNAPSHOT"
                else:
                    recorded_tonnes = Decimal(snapshot["unused_valid_tonnes"])
                    expiry = date.fromisoformat(snapshot["expiry_date"])
                    if any(date.fromisoformat(item["applied_on"]) >= expiry for item in applications):
                        status = "EXPIRED_AT_APPLICATION"
                    elif group["applied_tonnes"] > recorded_tonnes:
                        status = "EXCEEDS_SNAPSHOT_BALANCE"
                    else:
                        status = "MATCHES_RECORDED_SNAPSHOT"
        certificates.append({"certificate_id": cert_id, "source_categories": sources,
                             "snapshot_date": snapshot_date,
                             "snapshot_tonnes": str(recorded_tonnes) if recorded_tonnes is not None else None,
                             "applied_tonnes": str(group["applied_tonnes"]), "status": status,
                             "applications": applications})

    if any(check["status"] != "WITHIN_PROVISIONAL_CAP" for check in cap_checks) or any(
            item["status"] != "MATCHES_RECORDED_SNAPSHOT" for item in certificates):
        status = "REVIEW_REQUIRED"
    elif not cap_checks:
        status = "NO_ALLOCATIONS"
    elif not certificates:
        status = "NO_CARRIED_APPLICATIONS"
    else:
        status = "MATCHES_RECORDED_DATA"
    return {"pibo_id": pibo_id, "fy_start_year": fy_start_year, "source_fy_start_year": source_year,
            "report_status": "PROVISIONAL_RECONCILIATION", "review_status": status,
            "scope": "RECORDED_CARRIED_APPLICATIONS_ONLY", "eligibility_status": "NOT_VERIFIED",
            "cap_checks": cap_checks, "certificates": certificates}
