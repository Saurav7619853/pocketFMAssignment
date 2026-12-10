"""Strategy-pattern primitives for payments.

A ``PaymentStrategy`` encapsulates how one payment type is validated and
executed. The service layer never branches on payment type; it asks the
factory for a strategy and calls ``execute``.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


class PaymentConfigError(Exception):
    """Raised when a payment config is missing/invalid for its type (HTTP 422)."""


@dataclass(frozen=True)
class PaymentContext:
    """Everything a strategy needs to execute a charge."""

    order_id: int
    amount: float
    config: dict[str, Any]


@dataclass(frozen=True)
class PaymentResult:
    """Outcome of a strategy execution."""

    success: bool
    gateway_reference: str | None
    message: str


class PaymentStrategy(ABC):
    """Abstract payment strategy."""

    @abstractmethod
    def validate_config(self, config: dict[str, Any]) -> None:
        """Raise PaymentConfigError if the config is invalid for this type."""

    @abstractmethod
    def execute(self, context: PaymentContext) -> PaymentResult:
        """Attempt the charge and return a PaymentResult."""
