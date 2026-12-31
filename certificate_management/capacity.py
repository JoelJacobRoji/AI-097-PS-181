
"""Independent certificate ingestion and BR-06 annual capacity checks."""

from datetime import date
from decimal import Decimal

from .certificate import Certificate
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

    def get_certificate(self, certificate_id: str):
        return self._certificates.get(certificate_id.strip())

    def get_used_capacity(self, processor_id: str, fy_start_year: int):
        processor = self.registry.get_processor(processor_id)
        if processor is None:
            return Decimal("0.000")
        return processor.used_capacity.get(fy_start_year, Decimal("0.000"))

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

        certificate = processor.issue(
            certificate_id, category, tonnes, certificate_type,
            rc_flag, generation_date
        )
        # The processor is the only source of FY capacity usage.
        self._certificates[certificate_id] = certificate
        return certificate
