"""Capture provisional unused certificate balances at a recycling year end."""

from datetime import date
from decimal import Decimal


def capture_unused_inventory(history, year, on_date, certificates, allocation_states):
    """Snapshot currently recorded unused balances without deciding surplus eligibility."""
    if type(year) is not int or year not in history.records:
        raise ValueError("No closed recycling year exists for this FY")
    if type(on_date) is not date or on_date != date(year + 1, 3, 31):
        raise ValueError("Inventory date must be 31 March at the end of the requested FY")
    if any(pibo_id == history.pibo_id and state["last_date"] > on_date
           for (pibo_id, _, _), state in allocation_states.items()):
        raise ValueError("Cannot capture inventory after later PIBO allocation or financial events")
    if any(cert.owner_id == history.pibo_id and cert.last_event_date > on_date
           for cert in certificates.values()):
        raise ValueError("Cannot reconstruct inventory after a later certificate event")

    candidates = []
    for cert in certificates.values():
        unused = cert.valid_tonnes - cert.applied_tonnes
        if (cert.owner_id == history.pibo_id and cert.category == history.category
                and cert.status in ("TRANSFERRED", "APPLIED")
                and cert.is_date_and_capacity_valid(on_date) and unused > 0):
            candidates.append(cert)
    candidates.sort(key=lambda cert: (cert.expiry_date(), cert.generation_date, cert.certificate_id))

    entries = []
    total = Decimal("0.000")
    for cert in candidates:
        unused = cert.valid_tonnes - cert.applied_tonnes
        total += unused
        entries.append({"certificate_id": cert.certificate_id, "source_category": cert.category,
                        "certificate_type": cert.certificate_type, "rc_flag": cert.rc_flag,
                        "generation_date": cert.generation_date.isoformat(),
                        "expiry_date": cert.expiry_date().isoformat(), "unused_valid_tonnes": str(unused)})

    record = history.records[year]
    record["unused_inventory_status"] = "CAPTURED_PROVISIONAL"
    record["unused_inventory_date"] = on_date.isoformat()
    record["unused_valid_tonnes_total"] = total
    record["unused_certificates"] = entries
    return history.get_report(year)
