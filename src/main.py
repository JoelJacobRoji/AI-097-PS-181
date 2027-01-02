"""Provisional JSON Lines runner for EPR compliance and reporting."""

import argparse
import json
from decimal import Decimal, DecimalException, localcontext

from src.command_validation import validate_command
from src.rule_error import RuleError
from src.command_input import command_date, parse_command_line
from src.certificates.allocation import allocate_category_i, allocate_category_ii, allocate_category_iii
from src.certificates.processor import Processor
from src.certificates.trading import transfer_certificate, transfer_partial_certificate
from certificate_management.certificate import as_tonnes
from certificate_management.lifecycle import revoke_certificate
from src.compliance.backfill import backfill_recycling, fulfil_deferred_recycling, record_ec_payment
from src.compliance.category_i_report import get_category_i_report
from src.compliance.carry_forward_preview import preview_carry_forward
from src.compliance.carry_forward_reconciliation import reconcile_carry_forward
from src.compliance.company_overview import get_company_overview
from src.compliance.composting_estimate import estimate_composting_compliance
from src.compliance.fy_numbering import validate_fy_number
from src.compliance.obligations import calculate_category_obligations
from src.compliance.pibo import Pibo
from src.compliance.records import record_quantity_safely
from src.compliance.shortfalls import calculate_composting_shortfall, calculate_recycling_shortfall
from src.compliance.unused_inventory import capture_unused_inventory
from src.compliance.statement import ApplicationJournal, compliance_statement
from src.compliance.year_end import RecyclingYearHistory


def execute_command(command, pibos, processors, certificates, allocation_states, year_histories, journal=None):
    """Execute one command and return its result; records live for this run."""
    action = validate_command(command)

    if action == "REGISTER_PROCESSOR":
        processor = Processor(command["id"], command["name"], command["annual_capacity"])
        if processor.processor_id in processors:
            raise ValueError("Processor ID is already registered")
        processors[processor.processor_id] = processor
        return {"status": "registered", "processor_id": processor.processor_id}

    if action == "ISSUE_CERTIFICATE":
        processor_id = command["processor_id"]
        certificate_id = command["id"]
        if not isinstance(processor_id, str) or processor_id not in processors:
            raise ValueError("Processor is not registered")
        if not isinstance(certificate_id, str) or not certificate_id.strip():
            raise ValueError("Certificate ID must be a non-empty string")
        if certificate_id in certificates:
            raise ValueError("Certificate ID is already registered")
        generated = command_date(command["generation_date"], "Generation")
        certificate = processors[processor_id].issue(
            certificate_id, command["category"], command["tonnes"],
            command["type"], command["rc_flag"], generated
        )
        certificates[certificate_id] = certificate
        return {"status": "issued", "certificate_id": certificate_id,
                "valid_tonnes": str(certificate.valid_tonnes),
                "invalid_tonnes": str(certificate.invalid_tonnes),
                "expiry_date": certificate.expiry_date().isoformat()}

    if action == "CHECK_CERTIFICATE_DATE_CAPACITY":
        certificate_id = command["certificate_id"]
        if not isinstance(certificate_id, str) or certificate_id not in certificates:
            raise ValueError("Certificate is not registered")
        on_date = command_date(command["on_date"], "Check")
        certificate = certificates[certificate_id]
        return {"certificate_id": certificate_id, "on_date": on_date.isoformat(),
                "date_and_capacity_valid": certificate.is_date_and_capacity_valid(on_date)}

    if action in ("LIST_CERTIFICATE", "TRANSFER_CERTIFICATE", "GET_CERTIFICATE_STATUS", "REVOKE_CERTIFICATE"):
        certificate_id = command["certificate_id"]
        if not isinstance(certificate_id, str) or certificate_id not in certificates:
            raise ValueError("Certificate is not registered")
        on_date = command_date(command["on_date"], "Event")
        certificate = certificates[certificate_id]
        if action == "LIST_CERTIFICATE":
            certificate.list_for_trade(on_date)
        elif action == "REVOKE_CERTIFICATE":
            revoke_certificate(certificate, on_date)
        elif action == "TRANSFER_CERTIFICATE":
            buyer_id = command["buyer_id"]
            if not isinstance(buyer_id, str) or buyer_id not in pibos:
                raise ValueError("Buyer PIBO is not registered")
            remainder = None
            if "tonnes" in command:
                try:
                    amount = as_tonnes(command["tonnes"])
                except ValueError as exc:
                    raise RuleError("BR-12", str(exc)) from exc
                if amount < 1 or amount != amount.to_integral_value() or amount > certificate.valid_tonnes:
                    raise RuleError("BR-12", "Transfer requires an available whole-tonne lot of at least one tonne")
                if amount != certificate.valid_tonnes:
                    remainder_id = command.get("remainder_certificate_id")
                    if not isinstance(remainder_id, str) or not remainder_id.strip():
                        raise ValueError("Partial trade requires remainder_certificate_id")
                    if remainder_id in certificates:
                        raise ValueError("Remainder certificate ID is already registered")
                    fees, remainder = transfer_partial_certificate(
                        certificate, buyer_id, on_date, command["trade_value"], amount, remainder_id)
                    certificates[remainder_id] = remainder
                else:
                    fees = transfer_certificate(certificate, buyer_id, on_date, command["trade_value"])
            else:
                fees = transfer_certificate(certificate, buyer_id, on_date, command["trade_value"])
            result = {"certificate_id": certificate_id, "status": certificate.status,
                    "owner_id": certificate.owner_id,
                    **{key: str(value) for key, value in fees.items()}}
            if remainder is not None:
                result.update({"transferred_tonnes": str(certificate.valid_tonnes),
                               "remainder_certificate_id": remainder.certificate_id,
                               "remainder_tonnes": str(remainder.valid_tonnes),
                               "seller_processor_id": remainder.processor_id})
            return result
        else:
            certificate.update_expiry(on_date)
            return {"certificate_id": certificate_id, "status": certificate.status,
                    "owner_id": certificate.owner_id, "category": certificate.category,
                    "certificate_type": certificate.certificate_type,
                    "generation_date": certificate.generation_date.isoformat(),
                    "expiry_date": certificate.expiry_date().isoformat(),
                    "on_date": on_date.isoformat(),
                    "valid_tonnes": str(certificate.valid_tonnes),
                    "invalid_tonnes": str(certificate.invalid_tonnes),
                    "applied_tonnes": str(certificate.applied_tonnes),
                    "unused_valid_tonnes": str(certificate.valid_tonnes - certificate.applied_tonnes),
                    "parent_certificate_id": certificate.parent_certificate_id,
                    "retained_after_partial_trade": certificate.retained_after_partial_trade,
                    "revoked_on": certificate.revoked_on,
                    "date_and_capacity_valid": certificate.is_date_and_capacity_valid(on_date),
                    "rule_ids_status": "PARTIAL",
                    "rule_evaluations": [dict(entry) for entry in certificate.rule_evaluations]}
        return {"certificate_id": certificate_id, "status": certificate.status,
                "owner_id": certificate.owner_id}

    if action == "REGISTER_PIBO":
        pibo = Pibo(command["id"], command["name"], command["type"])
        if pibo.pibo_id in pibos:
            raise ValueError("PIBO ID is already registered")
        pibos[pibo.pibo_id] = pibo
        return {"status": "registered", "pibo_id": pibo.pibo_id}

    if action == "GET_RECYCLING_SUMMARY":
        pibo_id = command["pibo_id"]
        year = command["fy_start_year"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        if type(year) is not int or not 3 <= year <= 9998:
            raise ValueError("FY start must be a supported year")
        categories = {}
        for category in ("II", "III"):
            history = year_histories.get((pibo_id, category))
            if history is None or year not in history.records:
                categories[category] = {"status": "NO_CLOSED_REPORT"}
            else:
                report = history.get_report(year)
                categories[category] = {"status": "CLOSED", "report": {
                    name: str(value) if isinstance(value, Decimal) else value
                    for name, value in report.items()}}
        return {"pibo_id": pibo_id, "fy_start_year": year,
                "report_status": "PROVISIONAL", "scope": "CATEGORY_II_AND_III_RECYCLING_ONLY",
                "categories": categories}

    if action == "GET_CATEGORY_I_ALLOCATION_REPORT":
        pibo_id = command["pibo_id"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        return get_category_i_report(pibo_id, command["fy_start_year"], allocation_states)

    if action in ("GET_COMPANY_OVERVIEW", "GET_COMPLIANCE_STATEMENT"):
        pibo_id = command["pibo_id"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        if action == "GET_COMPLIANCE_STATEMENT":
            if journal is None:
                raise ValueError("Use run_commands to retain application order for statements")
            return compliance_statement(pibos[pibo_id], command["fy_start_year"], command["fy_number"],
                                        allocation_states, year_histories, certificates, journal)
        return get_company_overview(pibos[pibo_id], command["fy_start_year"], command["fy_number"],
                                    allocation_states, year_histories)

    if action == "RECONCILE_CARRY_FORWARD":
        pibo_id = command["pibo_id"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        return reconcile_carry_forward(pibo_id, command["fy_start_year"], allocation_states, year_histories)

    if action in ("INITIALIZE_RECYCLING_HISTORY", "CLOSE_RECYCLING_YEAR", "GET_RECYCLING_YEAR_REPORT", "GET_RECYCLING_HISTORY",
                  "RECORD_EC_PAYMENT", "BACKFILL_RECYCLING_SHORTFALL", "FULFIL_DEFERRED_RECYCLING",
                  "SNAPSHOT_UNUSED_CERTIFICATES", "PREVIEW_CARRY_FORWARD"):
        pibo_id = command["pibo_id"]
        category = command["category"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        if category not in ("I", "II", "III"):
            raise ValueError("Year-end recycling is currently supported for categories I, II and III")
        key = (pibo_id, category)
        if action == "INITIALIZE_RECYCLING_HISTORY":
            if key in year_histories:
                raise ValueError("Recycling history is already initialized")
            history = RecyclingYearHistory(
                pibo_id, category, command["first_fy_start_year"],
                command["previous_shortfall"], command["previous_deferred"],
                command["earlier_shortfall"], command["earlier_deferred"]
            )
            year_histories[key] = history
            return {"status": "history_initialized", "pibo_id": pibo_id, "category": category}
        if key not in year_histories:
            raise ValueError("Initialize prior recycling history before closing")
        if action == "PREVIEW_CARRY_FORWARD":
            result = preview_carry_forward(pibos[pibo_id], year_histories[key], command["fy_start_year"],
                                           command["next_fy_number"], allocation_states)
            return {name: str(value) if isinstance(value, Decimal) else value
                    for name, value in result.items()}
        if action == "GET_RECYCLING_HISTORY":
            result = year_histories[key].get_history()
            result["closed_years"] = [
                {name: str(value) if isinstance(value, Decimal) else value for name, value in report.items()}
                for report in result["closed_years"]]
            return result
        if action == "GET_RECYCLING_YEAR_REPORT":
            result = year_histories[key].get_report(command["fy_start_year"])
            return {name: str(value) if isinstance(value, Decimal) else value
                    for name, value in result.items()}
        on_date = command_date(command["on_date"], "Event")
        history = year_histories[key]
        if action == "RECORD_EC_PAYMENT":
            result = record_ec_payment(history, command["fy_start_year"], on_date,
                                       command["amount"], allocation_states)
        elif action == "BACKFILL_RECYCLING_SHORTFALL":
            if "tonnes" in command and command["tonnes"] is None:
                raise ValueError("Requested fulfilment tonnes must be a decimal string")
            result = backfill_recycling(history, command["fy_start_year"], on_date,
                                        certificates, allocation_states, command.get("tonnes"))
        elif action == "FULFIL_DEFERRED_RECYCLING":
            if "tonnes" in command and command["tonnes"] is None:
                raise ValueError("Requested fulfilment tonnes must be a decimal string")
            result = fulfil_deferred_recycling(history, command["fy_start_year"], on_date,
                                               certificates, allocation_states, command.get("tonnes"))
        elif action == "SNAPSHOT_UNUSED_CERTIFICATES":
            result = capture_unused_inventory(history, command["fy_start_year"], on_date,
                                              certificates, allocation_states)
        else:
            result = history.close_year(pibos[pibo_id], command["fy_start_year"], on_date,
                                        command["request_deferral"], allocation_states)
        return {name: str(value) if isinstance(value, Decimal) else value
                for name, value in result.items()}

    if action in ("ALLOCATE_CATEGORY_I", "ALLOCATE_CATEGORY_II", "ALLOCATE_CATEGORY_III"):
        pibo_id = command["pibo_id"]
        if not isinstance(pibo_id, str) or pibo_id not in pibos:
            raise ValueError("PIBO is not registered")
        on_date = command_date(command["on_date"], "Allocation")
        allocation_functions = {"ALLOCATE_CATEGORY_I": allocate_category_i,
                                "ALLOCATE_CATEGORY_II": allocate_category_ii,
                                "ALLOCATE_CATEGORY_III": allocate_category_iii}
        allocate = allocation_functions[action]
        return allocate(pibos[pibo_id], certificates, command["fy_start_year"],
                        command["fy_number"], on_date, allocation_states)

    if action not in ("RECORD_QUANTITY", "CALCULATE_OBLIGATIONS", "CALCULATE_RECYCLING_SHORTFALL",
                      "CALCULATE_COMPOSTING_SHORTFALL", "ESTIMATE_COMPOSTING_COMPLIANCE"):
        raise ValueError("Unknown command")
    pibo_id = command["pibo_id"]
    if not isinstance(pibo_id, str) or pibo_id not in pibos:
        raise ValueError("PIBO is not registered")
    pibo = pibos[pibo_id]

    if action == "RECORD_QUANTITY":
        record_quantity_safely(pibo, command["fy_start_year"], command["category"],
                               command["tonnes"], allocation_states)
        return {"status": "recorded", "pibo_id": pibo_id}

    validate_fy_number(pibo_id, command["fy_start_year"], command["fy_number"], allocation_states)

    if action == "ESTIMATE_COMPOSTING_COMPLIANCE":
        result = estimate_composting_compliance(
            pibo, command["fy_start_year"], command["fy_number"], command["caller_verified_tonnes"],
            command["request_deferral"], command["previous_shortfall"], command["previous_deferred"],
            command["earlier_shortfall"], command["earlier_deferred"])
    elif action == "CALCULATE_COMPOSTING_SHORTFALL":
        result = calculate_composting_shortfall(pibo, command["fy_start_year"], command["fy_number"],
                                                command["caller_verified_tonnes"])
    elif action == "CALCULATE_RECYCLING_SHORTFALL":
        result = calculate_recycling_shortfall(
            pibo, command["fy_start_year"], command["fy_number"],
            command["category"], command["verified_applied_tonnes"]
        )
    else:
        result = calculate_category_obligations(
            pibo, command["fy_start_year"], command["fy_number"], command["category"]
        )
    return {key: str(value) if isinstance(value, Decimal) else value
            for key, value in result.items()}


def run_commands(lines, stop_on_error=False):
    """Process JSON lines, optionally stopping after the first command error."""
    pibos = {}
    processors = {}
    certificates = {}
    allocation_states = {}
    year_histories = {}
    journal = ApplicationJournal()
    results = []
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        command = None
        try:
            command = parse_command_line(line)
            # Leave enough precision for stored kg-precision quantities and EC.
            # The local context does not change Decimal settings outside this command.
            with localcontext() as context:
                context.prec = 50
                result = execute_command(command, pibos, processors, certificates, allocation_states,
                                         year_histories, journal)
                journal.record(command, result, allocation_states, line_number)
        except json.JSONDecodeError:
            result = {"error": "Invalid JSON"}
        except DecimalException:
            result = {"error": "Decimal calculation could not be completed"}
        except KeyError as exc:
            result = {"error": "Missing field: " + str(exc.args[0])}
        except RuleError as exc:
            result = {"error": str(exc), "rule_id": exc.rule_id}
        except ValueError as exc:
            result = {"error": str(exc)}
        if ("error" in result and isinstance(command, dict)
                and command.get("command") in ("LIST_CERTIFICATE", "TRANSFER_CERTIFICATE", "REVOKE_CERTIFICATE")
                and result.get("rule_id") is None):
            result["rule_id"] = None
            result["rule_id_status"] = "UNRESOLVED"
        results.append({"line": line_number, **result})
        if stop_on_error and "error" in result:
            break
    return results


def main():
    parser = argparse.ArgumentParser(description="Run provisional EPR compliance commands")
    parser.add_argument("command_file", help="Path to a JSON-lines command file")
    parser.add_argument("--stop-on-error", action="store_true",
                        help="Stop at the first command error and return a nonzero exit code")
    parser.add_argument("--fail-on-error", action="store_true",
                        help="Process all commands but return a nonzero exit code if any fail")
    args = parser.parse_args()
    with open(args.command_file, encoding="utf-8") as command_file:
        results = run_commands(command_file, stop_on_error=args.stop_on_error)
    for result in results:
        print(json.dumps(result, ensure_ascii=False))
    if (args.stop_on_error or args.fail_on_error) and any("error" in result for result in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
