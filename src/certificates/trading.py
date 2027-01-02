"""Retain the existing command interface using shared trading logic."""

from certificate_management.trading import (
    TradeCalculationError,
    transfer_certificate as shared_transfer,
)


def transfer_certificate(certificate, buyer_id, on_date, trade_value):
    try:
        return shared_transfer(certificate, buyer_id, on_date, trade_value)
    except TradeCalculationError as exc:
        # The command runner already reports Decimal calculation failures.
        raise exc.__cause__ from exc
