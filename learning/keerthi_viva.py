"""Compare two team-created command sequences without changing the input file."""

import argparse
import json
from decimal import Decimal
from pathlib import Path

from src.main import run_commands


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "compliance_statement.jsonl"


def simulate(rc_tonnes, ii_first=False):
    commands = [json.loads(line) for line in EXAMPLE.read_text(encoding="utf-8").splitlines()]
    positions = {}
    for index, row in enumerate(commands):
        action = row["command"]
        if action == "ISSUE_CERTIFICATE" and row["id"] == "RC-I":
            row["tonnes"] = str(rc_tonnes)
        if action in ("ALLOCATE_CATEGORY_I", "ALLOCATE_CATEGORY_II"):
            positions[action] = index
    if ii_first:
        i = positions["ALLOCATE_CATEGORY_I"]
        j = positions["ALLOCATE_CATEGORY_II"]
        commands[i], commands[j] = commands[j], commands[i]

    results = run_commands((json.dumps(row) for row in commands), stop_on_error=True)
    last = results[-1]
    if "error" in last:
        raise ValueError(f"Line {last['line']}: {last['error']}")
    return last


def show(statement):
    for row in statement["applications"]:
        print(f"  {row['certificate_id']:8} {row['tonnes']:>8} t  "
              f"-> {row['category']} {row['purpose']}")
    for category in ("I", "II"):
        row = statement["categories"][category]
        print(f"  Category {category}: recycling gap {row['recycling_shortfall']} t, "
              f"EC INR {Decimal(row['ec_payable']):,.0f}")
    total = Decimal(statement["closed_totals"]["ec_payable"])
    print(f"  Total EC INR {total:,.0f}")
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rc-tonnes", type=int, default=40, help="Whole tonnes from 30 to 125")
    parser.add_argument("--quiz", action="store_true", help="Pause before revealing each result")
    args = parser.parse_args()
    # This example needs 30 t RC to close I. Other certificates use 75 of 200 t capacity.
    if not 30 <= args.rc_tonnes <= 125:
        parser.error("For this example, use 30 to 125 whole tonnes so both categories can close.")
    print(f"Practice only. RC-I {args.rc_tonnes} t, PLAIN-I 40 t, CAT-II 35 t.")
    print("Targets: I requires 30 t RC and 60 t recycling. II requires 40 t recycling.")
    print("Base rates: INR 5,000/t for I and INR 7,500/t for II. No deferral.")
    totals = []
    for ii_first, label in [(False, "I then II"), (True, "II then I")]:
        print(f"\n{label}")
        if args.quiz:
            input("Predict the two gaps and total EC, then press Enter to reveal. ")
        totals.append(show(simulate(args.rc_tonnes, ii_first)))
    print(f"\nEC difference (I first minus II first): INR {totals[0] - totals[1]:,.0f}")


if __name__ == "__main__":
    main()
