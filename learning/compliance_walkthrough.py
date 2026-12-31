"""Run a small, illustrative calculation using the existing compliance functions."""

from datetime import date
from decimal import Decimal

from src.compliance.carry_forward import carry_forward_limit
from src.compliance.recycled_content import calculate_recycled_content_obligation
from src.compliance.recycling_targets import calculate_targets
from src.compliance.refunds import calculate_full_shortfall_refund
from src.compliance.shortfall_decision import decide_shortfall
from src.compliance.target_base import calculate_target_base


def main():
    # Change these example values to practise; they are not official data.
    previous_quantities = ["100", "100"]
    current_category_i_quantity = "100"
    assumed_recycling_tonnes = Decimal("50")
    financial_year_number = 2

    base = calculate_target_base(previous_quantities)
    recycling_target = calculate_targets(base, "I", financial_year_number)["recycling"]
    rc_target = calculate_recycled_content_obligation(current_category_i_quantity)
    shortfall = recycling_target - assumed_recycling_tonnes
    carry_cap = carry_forward_limit(recycling_target)

    decision = decide_shortfall(
        recycling_target, shortfall, "I", True,
        True, False, False, False,
    )
    print("Illustrative arithmetic only; no certificate or payment is verified.")
    print("Target base:", base, "tonnes")
    print("Category I recycling target:", recycling_target, "tonnes")
    print("Category I recycled-content target:", rc_target, "tonnes")
    print("Assumed recycling applied:", assumed_recycling_tonnes, "tonnes")
    print("Recycling shortfall:", shortfall, "tonnes")
    print("Exact 10% carry-forward limit:", carry_cap, "tonnes")
    print("Deferral decision:", decision["deferral_status"])
    print("EC payable:", decision["ec_payable"], "rupees")
    if decision["ec_payable"] > 0:
        refund = calculate_full_shortfall_refund(
            decision["ec_payable"], date(2027, 3, 31), date(2028, 3, 31)
        )
        print("Illustrative refund if EC was paid and shortfall fulfilled:", refund, "rupees")
    else:
        print("No refund illustration: EC is zero.")


if __name__ == "__main__":
    main()
