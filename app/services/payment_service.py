"""Service layer for payments.

Resolves a payment strategy from the factory (Strategy + Factory pattern),
validates its config, executes the charge, and records the result. The service
never branches on payment type -- that knowledge lives in the strategies and
the factory registry.

Idempotency: replaying with an already-seen ``idempotency_id`` returns the
stored payment untouched, so a client retry never charges twice.
"""

from __future__ import annotations

from typing import Any

from app.core.clock import now_iso
from app.models.payment import Payment, PaymentStatus, PaymentType
from app.payments.base import PaymentConfigError, PaymentContext
from app.payments.factory import PaymentStrategyFactory, UnsupportedPaymentTypeError
from app.repositories.payment_repository import PaymentRepository


class PaymentNotFoundError(Exception):
    """Raised when a payment id does not exist (HTTP 404)."""


class PaymentService:
    def __init__(
        self,
        payment_repository: PaymentRepository,
        factory: PaymentStrategyFactory,
    ) -> None:
        self._payments = payment_repository
        self._factory = factory

    def get_payment(self, payment_id: int) -> Payment:
        payment = self._payments.get_by_id(payment_id)
        if payment is None:
            raise PaymentNotFoundError(f"Payment with id {payment_id} not found.")
        return payment

    def process_payment(
        self,
        order_id: int,
        amount: float,
        payment_type: PaymentType,
        config: dict[str, Any],
        idempotency_id: str,
    ) -> Payment:
        """Execute (or replay) a payment and persist the result.

        Raises UnsupportedPaymentTypeError / PaymentConfigError (both HTTP 422)
        before any payment record is created, so bad requests leave no trace.
        """
        # Idempotency: return the prior result without re-charging.
        existing = self._payments.get_by_idempotency(idempotency_id)
        if existing is not None:
            return existing

        # Resolve + validate before creating a record (factory raises on
        # unsupported type; strategy raises on bad config).
        strategy = self._factory.get_strategy(payment_type)
        strategy.validate_config(config)

        payment = self._payments.create(
            idempotency_id=idempotency_id,
            payment_type=payment_type,
            order_id=order_id,
            amount=amount,
        )

        result = strategy.execute(
            PaymentContext(order_id=order_id, amount=amount, config=config)
        )

        payment.status = PaymentStatus.SUCCESS if result.success else PaymentStatus.FAILED
        payment.gateway_reference = result.gateway_reference
        payment.updated_at = now_iso()
        return self._payments.save(payment)
