"""Compatibility interface for the command engine's certificate imports."""

from certificate_management.certificate import Certificate
from certificate_management.processor import Processor as SharedProcessor


class Processor(SharedProcessor):
    """Retain the original constructor name while using the shared ledger."""

    def __init__(self, processor_id, name, annual_capacity):
        super().__init__(processor_id, name, annual_capacity)
