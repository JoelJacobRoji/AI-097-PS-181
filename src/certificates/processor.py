"""Processor capacity and certificate issuance for an in-memory run."""

from datetime import date
from decimal import Decimal, InvalidOperation, localcontext

from src.rule_error import RuleError


def _tonnes(value, allow_zero):
    if not isinstance(value, (str, Decimal)):
        raise ValueError("Tonnes must be a decimal string or Decimal")
    try:
        quantity = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError("Tonnes must be a valid decimal number") from exc
    if not quantity.is_finite() or quantity < 0 or (quantity == 0 and not allow_zero):
        raise ValueError("Tonnes must be finite and positive" if not allow_zero else "Tonnes must be finite and non-negative")
    try:
        with localcontext() as context:
            context.prec = 28
            recorded = quantity.quantize(Decimal("0.001"))
    except InvalidOperation as exc:
        raise ValueError("Tonnes are too large") from exc
    if recorded != quantity:
        raise ValueError("Tonnes must not exceed three decimal places")
    return recorded


class Certificate:
    """Certificate quantities after the provisional capacity check."""

    def __init__(self, certificate_id, processor_id, category, certificate_type,
                 rc_flag, generation_date, valid_tonnes, invalid_tonnes):
        self.certificate_id = certificate_id
        self.processor_id = processor_id
        self.category = category
        self.certificate_type = certificate_type
        self.rc_flag = rc_flag
        self.generation_date = generation_date
        self.valid_tonnes = valid_tonnes
        self.invalid_tonnes = invalid_tonnes
        self.applied_tonnes = Decimal("0.000")
        self.status = "ISSUED"
        self.owner_id = None
        self.transferred_once = False
        self.last_event_date = generation_date
        self.rule_evaluations = []

    def expiry_date(self):
        """A certificate expires on 1 April of its generation FY plus two."""
        fy_start = self.generation_date.year if self.generation_date.month >= 4 else self.generation_date.year - 1
        return date(fy_start + 2, 4, 1)

    def is_date_and_capacity_valid(self, on_date):
        """Check dates and nonzero valid tonnes, not full application eligibility."""
        if type(on_date) is not date:
            raise ValueError("Check date must be a date")
        return self.valid_tonnes > 0 and self.generation_date <= on_date < self.expiry_date()

    
    def update_expiry(self, on_date):
        """Update expiry as of a date without permitting time to move backwards."""
        if type(on_date) is not date:
            raise ValueError("Event date must be a date")

        if on_date < self.last_event_date:
            raise RuleError(
                "BR-05",
                "Certificate events must be processed in date order"
            )

        outstanding = (
            self.status in ("ISSUED", "LISTED", "TRANSFERRED")
            or (
                self.status == "APPLIED"
                and self.applied_tonnes < self.valid_tonnes
            )
        )

        if on_date >= self.expiry_date() and outstanding:
            self.status = "EXPIRED"
            self.last_event_date = on_date
            self.rule_evaluations.append({
                "rule_id": "BR-05",
                "event": "EXPIRY_TRANSITION",
                "outcome": "EXPIRED",
                "on_date": on_date.isoformat()
            })

        return self.status


    def list_for_trade(self, on_date):
        """List a valid issued certificate; lifecycle interpretation is provisional."""
        self.update_expiry(on_date)
        if self.status != "ISSUED":
            raise RuleError("BR-05" if self.status == "EXPIRED" else "BR-12",
                            "Only an issued, unexpired certificate can be listed")
        if self.valid_tonnes <= 0:
            raise RuleError("BR-06",
                            "Certificate has no valid tonnes")
        self.status = "LISTED"
        self.last_event_date = on_date
        self.rule_evaluations.append({"rule_id": "BR-05", "event": "LISTING_DATE_CHECK",
                                      "outcome": "VALID", "on_date": on_date.isoformat()})


class Processor:
    """A processor with a registered annual capacity shared by categories."""

    def __init__(self, processor_id, name, annual_capacity):
        if not isinstance(processor_id, str) or not processor_id.strip():
            raise ValueError("Processor ID must be a non-empty string")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Processor name must be a non-empty string")
        self.processor_id = processor_id
        self.name = name
        self.annual_capacity = _tonnes(annual_capacity, allow_zero=True)
        self.used_capacity = {}
        self.last_generation_date = {}

    def issue(self, certificate_id, category, tonnes, certificate_type, rc_flag, generation_date):
        """Issue in date order within each processor/FY; split excess tonnes.

        Chronological processing and accepting earlier tonnes first are
        provisional interpretations of BR-06's FIFO wording. Same-day
        certificates are processed in command order until clarified.
        """
        if not isinstance(certificate_id, str) or not certificate_id.strip():
            raise ValueError("Certificate ID must be a non-empty string")
        if category not in ("I", "II", "III", "IV"):
            raise ValueError("Category must be I, II, III or IV")
        if certificate_type not in ("RECYCLING", "EOL"):
            raise ValueError("Certificate type must be RECYCLING or EOL")
        if not isinstance(rc_flag, bool):
            raise ValueError("RC flag must be true or false")
        if type(generation_date) is not date or not 2 <= generation_date.year <= 9997:
            raise ValueError("Generation date must be a supported date")
        quantity = _tonnes(tonnes, allow_zero=False)
        fy_start = generation_date.year if generation_date.month >= 4 else generation_date.year - 1
        last_date = self.last_generation_date.get(fy_start)
        if last_date is not None and generation_date < last_date:
            raise RuleError("BR-06",
                            "Certificates must be issued in date order within each processor and FY")

        used = self.used_capacity.get(fy_start, Decimal("0.000"))
        valid = min(quantity, self.annual_capacity - used)
        invalid = quantity - valid
        certificate = Certificate(certificate_id, self.processor_id, category, certificate_type,
                                  rc_flag, generation_date, valid, invalid)
        if invalid == 0:
            outcome = "WITHIN_CAPACITY"
        elif valid == 0:
            outcome = "NO_CAPACITY"
        else:
            outcome = "PARTIAL_CAPACITY"
        certificate.rule_evaluations.append({"rule_id": "BR-06", "event": "ISSUANCE_CAPACITY_CHECK",
                                             "outcome": outcome, "on_date": generation_date.isoformat(),
                                             "valid_tonnes": str(valid), "invalid_tonnes": str(invalid)})
        self.used_capacity[fy_start] = used + valid
        self.last_generation_date[fy_start] = generation_date
        return certificate
