"""Provisional JSON-lines command runner for PIBO obligation calculations."""

import argparse
import json
from decimal import Decimal

from src.compliance.obligations import calculate_category_obligations
from src.compliance.pibo import Pibo
from src.compliance.shortfalls import calculate_recycling_shortfall


def execute_command(command, pibos):
    """Execute one command and return its result; records live for this run."""
    if not isinstance(command, dict):
        raise ValueError("Command must be a JSON object")
    action = command["command"]

    if action == "REGISTER_PIBO":
        pibo = Pibo(command["id"], command["name"], command["type"])
        if pibo.pibo_id in pibos:
            raise ValueError("PIBO ID is already registered")
        pibos[pibo.pibo_id] = pibo
        return {"status": "registered", "pibo_id": pibo.pibo_id}

    if action not in ("RECORD_QUANTITY", "CALCULATE_OBLIGATIONS", "CALCULATE_RECYCLING_SHORTFALL"):
        raise ValueError("Unknown command")
    pibo_id = command["pibo_id"]
    if not isinstance(pibo_id, str) or pibo_id not in pibos:
        raise ValueError("PIBO is not registered")
    pibo = pibos[pibo_id]

    if action == "RECORD_QUANTITY":
        pibo.record_quantity(command["fy_start_year"], command["category"], command["tonnes"])
        return {"status": "recorded", "pibo_id": pibo_id}

    if action == "CALCULATE_RECYCLING_SHORTFALL":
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


def run_commands(lines):
    """Process one JSON object per line; return one result per non-empty line."""
    pibos = {}
    results = []
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            command = json.loads(line)
            result = execute_command(command, pibos)
        except json.JSONDecodeError:
            result = {"error": "Invalid JSON"}
        except KeyError as exc:
            result = {"error": "Missing field: " + str(exc.args[0])}
        except ValueError as exc:
            result = {"error": str(exc)}
        results.append({"line": line_number, **result})
    return results


def main():
    parser = argparse.ArgumentParser(description="Run provisional PIBO obligation commands")
    parser.add_argument("command_file", help="Path to a JSON-lines command file")
    args = parser.parse_args()
    with open(args.command_file, encoding="utf-8") as command_file:
        for result in run_commands(command_file):
            print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
