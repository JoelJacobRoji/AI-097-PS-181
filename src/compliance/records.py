"""Keep placed-on-market records consistent with existing allocations."""

from src.compliance.obligations import calculate_category_obligations
from src.compliance.pibo import Pibo


def record_quantity_safely(pibo, fy_start_year, category, quantity, allocation_states):
    """Reject a new record if it would change an already allocated obligation."""
    proposed = Pibo(pibo.pibo_id, pibo.name, pibo.pibo_type)
    proposed.quantities = dict(pibo.quantities)
    proposed.record_quantity(fy_start_year, category, quantity)

    for (pibo_id, year, allocated_category), state in allocation_states.items():
        if pibo_id != pibo.pibo_id or allocated_category != category:
            continue
        before = calculate_category_obligations(pibo, year, state["fy_number"], category)
        after = calculate_category_obligations(proposed, year, state["fy_number"], category)
        if category == "I":
            recorded_matches = (before["recycling"] == state["recycling_target"]
                                and before["recycled_content"] == state["rc_target"])
        else:
            recorded_matches = before["recycling"] == state["target"]
        if not recorded_matches:
            raise ValueError("Existing allocation does not match recorded obligations")
        if any(before[name] != after[name]
               for name in ("target_base", "recycling", "composting", "recycled_content")):
            raise ValueError("Quantity would change an existing allocated obligation")

    pibo.record_quantity(fy_start_year, category, quantity)
