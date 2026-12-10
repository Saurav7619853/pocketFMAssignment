"""Pydantic models for the payment domain.

Extends the problem statement's `payment (id, idempotencyId, mode,
PaymentType(Card/UPI))` entity. `payment_type` is the strategy selector;
`mode` is stored as a descriptor equal to the type value (schema fidelity, no
separate logic). Added fields (approved): `order_id`, `amount`, `status`,
`gateway_reference`, and timestamps.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class PaymentType(str, Enum):
    """Supported payment types; also the key used by the strategy factory."""

    CARD = "CARD"
    UPI = "UPI"


class PaymentStatus(str, Enum):
    """Result state of a payment."""

    PENDING = "PENDING"
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"


class Payment(BaseModel):
    """Persisted/domain payment model."""

    id: int = Field(..., description="Unique payment identifier.")
    idempotency_id: str = Field(..., description="Client-supplied key to dedupe retries.")
    mode: str = Field(..., description="Descriptor equal to the payment type value.")
    payment_type: PaymentType = Field(..., description="Strategy selector (CARD/UPI).")
    order_id: int = Field(..., description="Order this payment settles.")
    amount: float = Field(..., ge=0, description="Amount charged.")
    status: PaymentStatus = Field(default=PaymentStatus.PENDING, description="Payment result state.")
    gateway_reference: Optional[str] = Field(default=None, description="Transaction id from the strategy/provider.")
    created_at: str = Field(..., description="ISO-8601 creation timestamp.")
    updated_at: str = Field(..., description="ISO-8601 last-update timestamp.")


# --- Request bodies ---

class PayOrderRequest(BaseModel):
    """Pay an order using a payment type and type-specific config."""

    payment_type: PaymentType = Field(..., description="Which payment strategy to use.")
    config: dict[str, Any] = Field(default_factory=dict, description="Type-specific details (card fields, UPI vpa, ...).")
    idempotency_id: str = Field(..., min_length=1, description="Replay-safe key; same key returns the prior result.")


# --- Response views ---

class PaymentView(BaseModel):
    """Payment details for API responses (config is intentionally not echoed)."""

    id: int
    idempotency_id: str
    mode: str
    payment_type: PaymentType
    order_id: int
    amount: float
    status: PaymentStatus
    gateway_reference: Optional[str] = None
    created_at: str
    updated_at: str
