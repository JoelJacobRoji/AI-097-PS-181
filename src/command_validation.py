"""Required fields for the provisional team commands. Domain modules check values."""

YEAR = "pibo_id fy_start_year"
TARGET = YEAR + " fy_number"
CATEGORY_YEAR = YEAR + " category"
EVENT = CATEGORY_YEAR + " on_date"
FLAGS = "previous_shortfall previous_deferred earlier_shortfall earlier_deferred"
CERT_EVENT = "certificate_id on_date"

REQUIRED = {
    "REGISTER_PIBO": "id name type",
    "REGISTER_PROCESSOR": "id name annual_capacity",
    "RECORD_QUANTITY": CATEGORY_YEAR + " tonnes",
    "ISSUE_CERTIFICATE": "processor_id id generation_date category tonnes type rc_flag",
    "CHECK_CERTIFICATE_DATE_CAPACITY": CERT_EVENT,
    "LIST_CERTIFICATE": CERT_EVENT,
    "REVOKE_CERTIFICATE": CERT_EVENT,
    "TRANSFER_CERTIFICATE": CERT_EVENT + " buyer_id trade_value",
    "GET_CERTIFICATE_STATUS": CERT_EVENT,
    "CALCULATE_OBLIGATIONS": TARGET + " category",
    "CALCULATE_RECYCLING_SHORTFALL": TARGET + " category verified_applied_tonnes",
    "CALCULATE_COMPOSTING_SHORTFALL": TARGET + " caller_verified_tonnes",
    "ESTIMATE_COMPOSTING_COMPLIANCE": TARGET + " caller_verified_tonnes request_deferral " + FLAGS,
    "ALLOCATE_CATEGORY_I": TARGET + " on_date",
    "ALLOCATE_CATEGORY_II": TARGET + " on_date",
    "ALLOCATE_CATEGORY_III": TARGET + " on_date",
    "INITIALIZE_RECYCLING_HISTORY": "pibo_id category first_fy_start_year " + FLAGS,
    "GET_RECYCLING_HISTORY": "pibo_id category",
    "CLOSE_RECYCLING_YEAR": EVENT + " request_deferral",
    "RECORD_EC_PAYMENT": EVENT + " amount",
    "BACKFILL_RECYCLING_SHORTFALL": EVENT,
    "FULFIL_DEFERRED_RECYCLING": EVENT,
    "SNAPSHOT_UNUSED_CERTIFICATES": EVENT,
    "PREVIEW_CARRY_FORWARD": CATEGORY_YEAR + " next_fy_number",
    "RECONCILE_CARRY_FORWARD": YEAR,
    "GET_RECYCLING_YEAR_REPORT": CATEGORY_YEAR,
    "GET_RECYCLING_SUMMARY": YEAR,
    "GET_CATEGORY_I_ALLOCATION_REPORT": YEAR,
    "GET_COMPANY_OVERVIEW": TARGET,
    "GET_COMPLIANCE_STATEMENT": TARGET,
}

YEARS = {"fy_start_year", "first_fy_start_year", "fy_number", "next_fy_number"}
BOOLEANS = set(FLAGS.split()) | {"request_deferral", "rc_flag"}


def validate_command(command):
    """Validate before dispatch so incomplete commands cannot change state."""
    if not isinstance(command, dict):
        raise ValueError("Command must be a JSON object")
    action = command["command"]
    if not isinstance(action, str) or not action.strip():
        raise ValueError("Command must be a non-empty string")
    if action not in REQUIRED:
        raise ValueError("Unknown command")
    for field in REQUIRED[action].split():
        value = command[field]
        if field in YEARS and (type(value) is not int or value < 1):
            if field.endswith("number"):
                raise ValueError("Financial year number must be a positive whole number")
            raise ValueError("FY start must be a supported year")
        if field in BOOLEANS and type(value) is not bool:
            raise ValueError(f"{field} must be true or false")
        if field == "id" or field.endswith("_id"):
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field} must be a non-empty string")
    return action
