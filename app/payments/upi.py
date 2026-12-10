"""UPI payment strategy (simulated).

Requires a ``vpa`` (virtual payment address) containing ``@``. There is no real
gateway: the charge succeeds unless the vpa starts with ``fail``, which
simulates a failed collect request (handy for deterministic tests).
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


class UpiPaymentStrategy(PaymentStrategy):
    def validate_config(self, config: dict[str, Any]) -> None:
        vpa = config.get("vpa")
        if not vpa or "@" not in str(vpa):
            raise PaymentConfigError(
                "UPI payment requires a valid 'vpa' (e.g. name@bank)."
            )

    def execute(self, context: PaymentContext) -> PaymentResult:
        vpa = str(context.config["vpa"])
        if vpa.lower().startswith("fail"):
            return PaymentResult(
                success=False,
                gateway_reference=None,
                message="UPI collect request failed.",
            )
        reference = f"UPI-{uuid.uuid4().hex[:12]}"
        return PaymentResult(
            success=True,
            gateway_reference=reference,
            message="UPI payment successful.",
        )
