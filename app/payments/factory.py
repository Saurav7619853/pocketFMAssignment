"""Factory that maps a PaymentType to its PaymentStrategy.

New payment types are supported by writing a strategy and registering it here
(or via ``register`` at startup) -- callers that use ``get_strategy`` never
change. ``default_factory`` wires up the built-in CARD and UPI strategies.
"""

from __future__ import annotations

from app.models.payment import PaymentType
from app.payments.base import PaymentStrategy
from app.payments.card import CardPaymentStrategy
from app.payments.upi import UpiPaymentStrategy


class UnsupportedPaymentTypeError(Exception):
    """Raised when no strategy is registered for a payment type (HTTP 422)."""


class PaymentStrategyFactory:
    def __init__(self) -> None:
        self._registry: dict[PaymentType, PaymentStrategy] = {}

    def register(self, payment_type: PaymentType, strategy: PaymentStrategy) -> None:
        self._registry[payment_type] = strategy

    def get_strategy(self, payment_type: PaymentType) -> PaymentStrategy:
        strategy = self._registry.get(payment_type)
        if strategy is None:
            raise UnsupportedPaymentTypeError(
                f"No payment strategy registered for type '{payment_type}'."
            )
        return strategy

    def supported_types(self) -> list[PaymentType]:
        return list(self._registry.keys())


def default_factory() -> PaymentStrategyFactory:
    """Build a factory with the built-in strategies registered."""
    factory = PaymentStrategyFactory()
    factory.register(PaymentType.CARD, CardPaymentStrategy())
    factory.register(PaymentType.UPI, UpiPaymentStrategy())
    return factory
