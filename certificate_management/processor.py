"""Shared processor registration and BR-06 capacity ledger."""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Dict, Optional

from src.rule_error import RuleError
from .certificate import Certificate, as_tonnes, financial_year_start


@dataclass
class Processor:
    """One processor and its annual capacity ledger."""

    processor_id: str
    name: str
    annual_capacity_tonnes: Decimal
    used_capacity: dict = field(init=False, default_factory=dict)
    last_generation_date: dict = field(init=False, default_factory=dict)

    def __post_init__(self):
        if not isinstance(self.processor_id, str) or not self.processor_id.strip():
            raise ValueError("Processor ID must be a non-empty string")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Processor name must be a non-empty string")
        # Zero capacity is provisionally allowed for command compatibility.
        self.annual_capacity_tonnes = as_tonnes(self.annual_capacity_tonnes)

    @property
    def annual_capacity(self):
        """Previous command-engine attribute name."""
        return self.annual_capacity_tonnes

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
        quantity = as_tonnes(tonnes)
        if quantity == 0:
            raise ValueError("Issued tonnes must be positive.")
        fy_start = financial_year_start(generation_date)
        last_date = self.last_generation_date.get(fy_start)
        if last_date is not None and generation_date < last_date:
            raise RuleError("BR-06",
                            "Certificates must be issued in date order within each processor and FY")

        used = self.used_capacity.get(fy_start, Decimal("0.000"))
        if self.annual_capacity_tonnes < used:
            raise ValueError("Registered capacity is below already used capacity.")
        valid = min(quantity, self.annual_capacity_tonnes - used)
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


class ProcessorRegistry:
    """Stores and manages registered processors."""

    def __init__(self):
        self._processors: Dict[str, Processor] = {}

    def register_processor(
        self,
        processor_id: str,
        name: str,
        annual_capacity_tonnes
    ) -> Processor:

        if not isinstance(processor_id, str) or not processor_id.strip():
            raise ValueError("Processor ID must be a non-empty string")
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Processor name must be a non-empty string")
        processor = Processor(
            processor_id.strip(),
            name.strip(),
            annual_capacity_tonnes
        )

        if processor.processor_id in self._processors:
            raise ValueError(
                f"Processor {processor.processor_id} is already registered."
            )

        self._processors[processor.processor_id] = processor
        return processor

    def get_processor(self, processor_id: str) -> Optional[Processor]:
        return self._processors.get(processor_id.strip())

    def is_registered(self, processor_id: str) -> bool:
        return processor_id.strip() in self._processors

    def get_all_processors(self) -> list[Processor]:
        return list(self._processors.values())
