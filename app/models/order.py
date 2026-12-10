"""Pydantic models for the order domain.

Extends the problem statement's `order (id, cartId, amount, status, paymentId)`
entity. Added fields (approved): `user_id` (denormalized from the cart for
per-user lookups) and `created_at` / `updated_at` timestamps. `amount` is a
snapshot of the cart's total at placement time; `payment_id` is null until the
order is paid.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field

from app.models.cart import CartItemView


class OrderStatus(str, Enum):
    """Lifecycle state of an order."""

    INITIATED = "INITIATED"
    INPROGRESS = "INPROGRESS"
    PLACED = "PLACED"
    CANCELLED = "CANCELLED"


class Order(BaseModel):
    """Persisted/domain order model."""

    id: int = Field(..., description="Unique order identifier.")
    cart_id: int = Field(..., description="The checked-out cart this order was placed from.")
    user_id: int = Field(..., description="Owner of the order (denormalized from the cart).")
    amount: float = Field(..., ge=0, description="Total amount snapshotted at placement time.")
    status: OrderStatus = Field(default=OrderStatus.INITIATED, description="Order lifecycle status.")
    payment_id: Optional[int] = Field(default=None, description="Linked payment id once paid.")
    created_at: str = Field(..., description="ISO-8601 creation timestamp.")
    updated_at: str = Field(..., description="ISO-8601 last-update timestamp.")


# --- Request bodies ---

class PlaceOrderRequest(BaseModel):
    """Place an order from a user's active (checked-out) cart."""

    user_id: int = Field(..., ge=1, description="User whose active cart becomes the order.")


# --- Response views ---

class OrderView(BaseModel):
    """An order enriched with the frozen cart's line items for convenience."""

    id: int
    cart_id: int
    user_id: int
    amount: float
    status: OrderStatus
    payment_id: Optional[int] = None
    items: list[CartItemView] = Field(default_factory=list, description="Line items from the frozen cart.")
    created_at: str
    updated_at: str
