"""Input checks for the team's provisional JSON Lines format."""

import json
from datetime import date


def _unique_fields(pairs):
    """Check keys before a normal dictionary would overwrite duplicates."""
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"Duplicate field: {key}")
        fields[key] = value
    return fields


def _invalid_constant(token):
    """Python's JSON decoder otherwise permits NaN and signed infinities."""
    raise ValueError("Invalid JSON")


def parse_command_line(line):
    return json.loads(line, object_pairs_hook=_unique_fields, parse_constant=_invalid_constant)


def command_date(value, label):
    """Require a real calendar date in exactly YYYY-MM-DD on all Python versions."""
    try:
        parsed = date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} date must use YYYY-MM-DD") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{label} date must use YYYY-MM-DD")
    return parsed
