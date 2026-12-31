
"""Independent certificate ingestion and BR-06 annual capacity checks."""

from datetime import date
from decimal import Decimal

from .certificate import Certificate, as_tonnes, financial_year_start
from .processor import ProcessorRegistry


class CapacityManager:
    """Track issued certificates across registered processors and FYs.

    Provisional FIFO: accept earlier generation dates up to capacity,
    reject out-of-order issuance within a processor/FY and process
    same-day certificates in call order.
    """

    def __init__(self, registry: ProcessorRegistry):
        self.registry = registry
        self._certificates = {}
        self._used_capacity = {}
        self._last_generation_date = {}

    def get_certificate(self, certificate_id: str):
        return self._certificates.get(certificate_id.strip())

    def get_used_capacity(self, processor_id: str, fy_start_year: int):
        return self._used_capacity.get(
            (processor_id.strip(), fy_start_year),
            Decimal("0.000")
        )

    def issue_certificate(
        self, certificate_id: str, processor_id: str, category: str,
        tonnes, certificate_type: str, rc_flag: bool, generation_date: date
    ) -> Certificate:

        if not isinstance(certificate_id, str) or not certificate_id.strip():
            raise ValueError("Certificate ID is required.")

        if not isinstance(processor_id, str) or not processor_id.strip():
            raise ValueError("Processor ID is required.")

        certificate_id = certificate_id.strip()
        processor_id = processor_id.strip()

        if certificate_id in self._certificates:
            raise ValueError("Certificate ID is already registered.")

        processor = self.registry.get_processor(processor_id)

        if processor is None:
            raise ValueError("Processor is not registered.")

        quantity = as_tonnes(tonnes)

        if quantity == 0:
            raise ValueError("Issued tonnes must be positive.")

        capacity = as_tonnes(processor.annual_capacity_tonnes)
        fy = financial_year_start(generation_date)
        key = (processor_id, fy)

        last_date = self._last_generation_date.get(key)

        if last_date is not None and generation_date < last_date:
            raise ValueError(
                "Certificates must be issued in generation date order."
            )

        used = self.get_used_capacity(processor_id, fy)

        if capacity < used:
            raise ValueError(
                "Registered capacity is below already used capacity."
            )

        valid = min(quantity, capacity - used)
        invalid = quantity - valid

        certificate = Certificate(
            certificate_id, processor_id, category, certificate_type,
            rc_flag, generation_date, valid, invalid
        )

        # Update records only after all validations succeed.
        self._certificates[certificate_id] = certificate
        self._used_capacity[key] = used + valid
        self._last_generation_date[key] = generation_date

        return certificate
