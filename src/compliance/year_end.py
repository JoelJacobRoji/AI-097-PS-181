"""Provisional recycling year-end deferral and EC."""

from datetime import date
from decimal import Decimal

from src.compliance.obligations import calculate_category_obligations
from src.compliance.shortfall_decision import decide_shortfall


class RecyclingYearHistory:
    """Maintain explicit earlier history and sequential closed years for one category."""

    def __init__(self, pibo_id, category, first_fy_start_year,
                 previous_shortfall, previous_deferred, earlier_shortfall, earlier_deferred):
        if not isinstance(pibo_id, str) or not pibo_id.strip():
            raise ValueError("PIBO ID must be a non-empty string")
        if category not in ("I", "II", "III"):
            raise ValueError("Year-end recycling is currently supported for categories I, II and III")
        if type(first_fy_start_year) is not int or not 3 <= first_fy_start_year <= 9998:
            raise ValueError("First FY start must be a supported year")
        flags = (previous_shortfall, previous_deferred, earlier_shortfall, earlier_deferred)
        if any(type(flag) is not bool for flag in flags):
            raise ValueError("History values must be true or false")
        if (previous_deferred and not previous_shortfall) or (earlier_deferred and not earlier_shortfall):
            raise ValueError("A deferred year must have a shortfall")

        self.pibo_id = pibo_id
        self.category = category
        self.first_fy_start_year = first_fy_start_year
        self.earlier = {
            first_fy_start_year - 1: {"had_shortfall": previous_shortfall, "deferred": previous_deferred},
            first_fy_start_year - 2: {"had_shortfall": earlier_shortfall, "deferred": earlier_deferred},
        }
        self.records = {}

    def close_year(self, pibo, fy_start_year, on_date, request_deferral, allocation_states):
        """Close a calculated obligation exactly at FY end, using a rolling 3-FY window.

        The caller provides explicit prior history and must allocate certificates
        before closing. Rolling-window behaviour and prior-history inputs are
        provisional until the organisers clarify BR-09.
        """
        if pibo.pibo_id != self.pibo_id:
            raise ValueError("PIBO does not match the year-end history")
        if type(fy_start_year) is not int or not 3 <= fy_start_year <= 9998:
            raise ValueError("FY start must be a supported year")
        if type(on_date) is not date or on_date != date(fy_start_year + 1, 3, 31):
            raise ValueError("Close date must be 31 March at the end of the requested FY")
        if type(request_deferral) is not bool:
            raise ValueError("Deferral request must be true or false")
        expected_year = self.first_fy_start_year + len(self.records)
        if fy_start_year != expected_year:
            raise ValueError("Years must be closed once each, in consecutive FY order")

        key = (self.pibo_id, fy_start_year, self.category)
        state = allocation_states.get(key)
        if state is None:
            raise ValueError("Run allocation for this PIBO, FY and category before closing")
        if state.get("closed", False):
            raise ValueError("This recycling year is already closed")
        if any(other_pibo == self.pibo_id and other_state["last_date"] > on_date
               for (other_pibo, _, _), other_state in allocation_states.items()):
            raise ValueError("Cannot close before a later allocation for this PIBO")
        for (other_pibo, other_year, other_category), other_state in allocation_states.items():
            if (other_pibo == self.pibo_id and other_category == self.category
                    and other_year < fy_start_year and not other_state.get("closed", False)):
                raise ValueError("Close earlier allocated years for this category first")

        obligations = calculate_category_obligations(pibo, fy_start_year, state["fy_number"], self.category)
        if self.category == "I":
            if (obligations["recycling"] != state["recycling_target"]
                    or obligations["recycled_content"] != state["rc_target"]):
                raise ValueError("The recorded obligations changed after allocation")
            if state["rc_applied"] < state["rc_target"]:
                raise ValueError("Category I year-end with an RC shortfall needs clarification")
            target = state["recycling_target"]
            applied = state["recycling_applied"]
        else:
            if obligations["recycling"] != state["target"]:
                raise ValueError("The recorded obligation changed after allocation")
            target = state["target"]
            applied = state["total_applied"]
        shortfall = target - applied
        applications = [dict(application) for application in state["applications"]]
        recycling_applications = [entry for entry in applications if entry["purpose"] == "RECYCLING"]
        if sum((Decimal(entry["tonnes"]) for entry in recycling_applications), Decimal("0")) != applied:
            raise ValueError("Applied certificate records do not match the allocation total")
        if self.category == "I":
            rc_applications = [entry for entry in applications if entry["purpose"] == "RC"]
            if (len(rc_applications) + len(recycling_applications) != len(applications)
                    or sum((Decimal(entry["tonnes"]) for entry in rc_applications), Decimal("0")) != state["rc_applied"]):
                raise ValueError("RC certificate records do not match the allocation total")
        elif len(recycling_applications) != len(applications):
            raise ValueError("Unexpected certificate application purpose")

        def history_for(year):
            if year in self.records:
                record = self.records[year]
                return {"had_shortfall": record["shortfall"] > 0, "deferred": record["deferred"]}
            return self.earlier[year]

        previous = history_for(fy_start_year - 1)
        earlier = history_for(fy_start_year - 2)
        decision = decide_shortfall(target, shortfall, self.category, request_deferral,
                                   previous["had_shortfall"], previous["deferred"],
                                   earlier["had_shortfall"], earlier["deferred"])
        deferred = decision["deferred"]
        deferral_status = decision["deferral_status"]
        ec_payable = decision["ec_payable"]
        rule_evaluations = [dict(entry) for entry in state["rule_evaluations"]]
        rule_evaluations.append({"rule_id": "BR-09", "event": "DEFERRAL_CHECK",
                                 "outcome": deferral_status, "on_date": on_date.isoformat()})
        if not deferred:
            rule_evaluations.append({"rule_id": "BR-10", "event": "EC_CALCULATION",
                                     "outcome": "CALCULATED", "on_date": on_date.isoformat()})
        record = {"pibo_id": self.pibo_id, "fy_start_year": fy_start_year,
                  "category": self.category, "target": target, "applied": applied,
                  "shortfall": shortfall, "deferred": deferred, "deferral_status": deferral_status,
                  "previous_shortfall": previous["had_shortfall"],
                  "earlier_shortfall": earlier["had_shortfall"], "ec_payable": ec_payable,
                  "carry_forward_applied": state["carried_applied"],
                  "eol_applied": state.get("eol_applied", Decimal("0.000")),
                  "cross_category_applied": state.get("cross_applied", Decimal("0.000")),
                  "applications": applications, "report_status": "PROVISIONAL",
                  "ec_paid": Decimal("0"), "payments": [],
                  "backfilled_tonnes": Decimal("0"), "remaining_shortfall": shortfall,
                  "backfill_applications": [], "refund_due_unrounded": None,
                  "backfill_completed_on": None,
                  "deferred_fulfilled_tonnes": Decimal("0"), "deferred_applications": [],
                  "deferred_fulfilled_on": None,
                  "refunds_status": "NOT_YET_CALCULATED", "rule_ids_status": "PARTIAL",
                  "rule_evaluations": rule_evaluations,
                  "unused_inventory_status": "NOT_CAPTURED",
                  "unused_inventory_date": None, "unused_valid_tonnes_total": None,
                  "unused_certificates": [],
                  "carry_forward_surplus_status": "NOT_IMPLEMENTED"}
        if self.category == "I":
            record["rc_target"] = state["rc_target"]
            record["rc_applied"] = state["rc_applied"]
            record["rc_shortfall"] = state["rc_target"] - state["rc_applied"]
        self.records[fy_start_year] = record
        state["closed"] = True
        state["last_date"] = on_date
        return self.get_report(fy_start_year)

    def get_report(self, fy_start_year):
        """Return a copy of a closed year's provisional recycling report."""
        if type(fy_start_year) is not int or fy_start_year not in self.records:
            raise ValueError("No closed recycling year exists for this FY")
        record = self.records[fy_start_year]
        outstanding = record["ec_payable"] - record["ec_paid"]
        if record["ec_payable"] == 0:
            payment_status = "NO_EC_DUE_DEFERRED" if record["deferred"] else "NO_EC_DUE"
        elif record["ec_paid"] == 0:
            payment_status = "UNPAID"
        elif outstanding > 0:
            payment_status = "PARTIALLY_PAID"
        else:
            payment_status = "PAID"
        return {**record, "ec_outstanding": outstanding, "payment_status": payment_status,
                **{name: [dict(entry) for entry in record[name]]
                   for name in ("applications", "payments", "backfill_applications",
                                "deferred_applications", "rule_evaluations", "unused_certificates")}}

    def get_history(self):
        """Return caller-supplied prior flags and closed years in FY order."""
        prior_years = [{"fy_start_year": year, **self.earlier[year]} for year in sorted(self.earlier)]
        return {"pibo_id": self.pibo_id, "category": self.category,
                "report_status": "PROVISIONAL_RECYCLING_HISTORY",
                "prior_history_source": "CALLER_SUPPLIED",
                "prior_history": prior_years,
                "closed_years": [self.get_report(year) for year in sorted(self.records)]}
