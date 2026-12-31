"""Estimate Category IV outcomes from caller-asserted inputs."""

from src.compliance.shortfall_decision import decide_shortfall
from src.compliance.shortfalls import calculate_composting_shortfall


def estimate_composting_compliance(pibo, fy_start_year, fy_number, verified_tonnes,
                                   request_deferral, previous_shortfall, previous_deferred,
                                   earlier_shortfall, earlier_deferred):
    """Calculate an estimate without verifying or recording a year-end decision."""
    shortfall = calculate_composting_shortfall(pibo, fy_start_year, fy_number, verified_tonnes)
    decision = decide_shortfall(shortfall["composting_target"], shortfall["composting_shortfall"],
                               "IV", request_deferral, previous_shortfall, previous_deferred,
                               earlier_shortfall, earlier_deferred)
    return {**shortfall, "report_status": "PROVISIONAL_ESTIMATE_ONLY",
            "history_verification_status": "CALLER_ASSERTED_NOT_CHECKED",
            "estimated_deferred": decision["deferred"],
            "estimated_deferral_status": decision["deferral_status"],
            "estimated_ec": decision["ec_payable"]}
