
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Dict, Optional


@dataclass
class Processor:
    """Stores the registration details of a processor."""

    processor_id: str
    name: str
    annual_capacity_tonnes: Decimal

    def __post_init__(self):
        self.processor_id = self.processor_id.strip()
        self.name = self.name.strip()

        if not self.processor_id:
            raise ValueError("Processor ID cannot be empty.")

        if not self.name:
            raise ValueError("Processor name cannot be empty.")

        try:
            capacity = Decimal(str(self.annual_capacity_tonnes))
        except (InvalidOperation, ValueError):
            raise ValueError("Annual capacity must be a valid number.")

        if not capacity.is_finite() or capacity <= Decimal("0"):
            raise ValueError("Annual capacity must be greater than zero.")

        self.annual_capacity_tonnes = capacity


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

        processor = Processor(
            processor_id,
            name,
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
