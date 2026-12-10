"""Card payment strategy (simulated).

Requires ``card_number``, ``expiry``, and ``cvv`` in the config. There is no
real gateway: the charge succeeds unless the card number ends in ``0000``,
which simulates a decline (handy for deterministic tests).
"""

from __future__ import annotations

import uuid
from typing import Any

from app.payments.base import (
    PaymentConfigError,
    PaymentContext,
    PaymentResult,
    PaymentStrategy,
)

REQUIRED_FIELDS = ("card_number", "expiry", "cvv")


class CardPaymentStrategy(PaymentStrategy):
    def validate_config(self, config: dict[str, Any]) -> None:
        missing = [f for f in REQUIRED_FIELDS if not config.get(f)]
        if missing:
            raise PaymentConfigError(
                f"Card payment requires config fields: {', '.join(missing)}."
            )

    def execute(self, context: PaymentContext) -> PaymentResult:
        card_number = str(context.config["card_number"])
        if card_number.endswith("0000"):
            return PaymentResult(
                success=False,
                gateway_reference=None,
                message="Card declined by issuer.",
            )
        reference = f"CARD-{uuid.uuid4().hex[:12]}"
        return PaymentResult(
            success=True,
            gateway_reference=reference,
            message="Card charged successfully.",
        )
