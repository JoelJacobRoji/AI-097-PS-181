
"""Standalone certificate record and BR-05 date checks."""

from dataclasses import dataclass, field
from typing import Optional
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext


def financial_year_start(day: date) -> int:
    if type(day) is not date:
        raise ValueError("Date must be a calendar date.")

    return day.year if day.month >= 4 else day.year - 1


def as_tonnes(value) -> Decimal:
    """Validate a non-negative quantity at kilogram precision."""

    if not isinstance(value, (str, Decimal)):
        raise ValueError("Tonnes must be a decimal string or Decimal.")

    try:
        amount = Decimal(value)

        if not amount.is_finite() or amount < 0:
            raise ValueError("Tonnes must be finite and non-negative.")

        with localcontext() as context:
            context.prec = 28
            recorded = amount.quantize(Decimal("0.001"))

    except InvalidOperation as exc:
        raise ValueError("Invalid or unsupported tonne quantity (invalid number or too large).") from exc

    if recorded != amount:
        raise ValueError("Tonnes must not exceed three decimal places.")

    return recorded


@dataclass
class Certificate:
    certificate_id: str
    processor_id: str
    category: str
    certificate_type: str
    rc_flag: bool
    generation_date: date
    valid_tonnes: Decimal
    invalid_tonnes: Decimal
    status: str = field(init=False, default="ISSUED")
    owner_id: Optional[str] = field(init=False, default=None)
    transferred_once: bool = field(init=False, default=False)
    parent_certificate_id: Optional[str] = field(init=False, default=None)
    retained_after_partial_trade: bool = field(init=False, default=False)
    revoked_on: Optional[str] = field(init=False, default=None)
    applied_tonnes: Decimal = field(
        init=False, default=Decimal("0.000")
    )
    last_event_date: date = field(init=False)
    rule_evaluations: list = field(init=False, default_factory=list)

    def __post_init__(self):

        for identifier in (self.certificate_id, self.processor_id):
            if not isinstance(identifier, str) or not identifier.strip():
                raise ValueError("Certificate and processor IDs are required.")

        if self.category not in ("I", "II", "III", "IV"):
            raise ValueError("Invalid plastic category.")

        if self.certificate_type not in ("RECYCLING", "EOL"):
            raise ValueError("Invalid certificate type.")

        if not isinstance(self.rc_flag, bool):
            raise ValueError("RC flag must be true or false.")

        if type(self.generation_date) is not date:
            raise ValueError("Generation date must be a calendar date.")

        if not 2 <= self.generation_date.year <= 9997:
            raise ValueError("Generation date is outside the supported range.")

        self.valid_tonnes = as_tonnes(self.valid_tonnes)
        self.invalid_tonnes = as_tonnes(self.invalid_tonnes)

        if self.valid_tonnes == 0 and self.invalid_tonnes == 0:
            raise ValueError("Issued certificate tonnes must be positive.")
        self.last_event_date = self.generation_date

    def expiry_date(self) -> date:
        return date(
            financial_year_start(self.generation_date) + 2, 4, 1
        )

    def is_date_and_capacity_valid(self, on_date: date) -> bool:

        if type(on_date) is not date:
            raise ValueError("Check date must be a calendar date.")

        return (
            self.valid_tonnes > 0
            and self.generation_date <= on_date < self.expiry_date()
        )

    def update_expiry(self, on_date: date) -> str:
        """Compatibility entry point used by the command engine."""
        from .lifecycle import update_expiry
        return update_expiry(self, on_date)

    def list_for_trade(self, on_date: date) -> None:
        """Compatibility entry point used by the command engine."""
        from .lifecycle import list_certificate
        list_certificate(self, on_date)
