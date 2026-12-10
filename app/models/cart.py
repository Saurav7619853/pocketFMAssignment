"""Pydantic models for the shopping-cart domain.

Extends the problem statement's `cart (id, userId, List<Item>, status)` entity.
`status` is an enum (ACTIVE / CHECKED_OUT / DISCARDED) and `created_at` /
`updated_at` timestamps are added for ordering, auditing, and future
abandoned-cart cleanup.

Item price is intentionally NOT stored on the cart item: cart totals are
computed live from the product catalog, so they always reflect current prices.
The price snapshot happens later, at order creation.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class CartStatus(str, Enum):
    """Lifecycle state of a cart. ACTIVE corresponds to the problem's "NOT"."""

    ACTIVE = "ACTIVE"
    CHECKED_OUT = "CHECKED_OUT"
    DISCARDED = "DISCARDED"


class CartItem(BaseModel):
    """A single line item: a product and its quantity."""

    product_id: int = Field(..., description="Id of the product in the cart.")
    quantity: int = Field(..., ge=1, description="Quantity of the product, at least 1.")


class Cart(BaseModel):
    """Persisted/domain cart model."""

    id: int = Field(..., description="Unique cart identifier.")
    user_id: int = Field(..., description="Owner of the cart.")
    items: list[CartItem] = Field(default_factory=list, description="Line items in the cart.")
    status: CartStatus = Field(default=CartStatus.ACTIVE, description="Cart lifecycle status.")
    created_at: str = Field(..., description="ISO-8601 creation timestamp.")
    updated_at: str = Field(..., description="ISO-8601 last-update timestamp.")


# --- Request bodies ---

class AddItemRequest(BaseModel):
    """Add a product to the active cart (or increase its quantity)."""

    product_id: int = Field(..., description="Product to add.")
    quantity: int = Field(1, ge=1, description="Quantity to add (defaults to 1).")


class UpdateItemRequest(BaseModel):
    """Set the absolute quantity of a product already in the cart."""

    quantity: int = Field(..., ge=1, description="New absolute quantity, at least 1.")


# --- Response views (computed, not persisted) ---

class CartItemView(BaseModel):
    """A cart line item enriched with live catalog data."""

    product_id: int
    name: str
    unit_price: float
    quantity: int
    subtotal: float


class CartView(BaseModel):
    """A cart with computed totals for API responses."""

    id: int
    user_id: int
    status: CartStatus
    items: list[CartItemView] = Field(default_factory=list)
    total_items: int = Field(..., ge=0, description="Sum of all item quantities.")
    total_amount: float = Field(..., ge=0, description="Sum of all line subtotals at current prices.")
    created_at: str
    updated_at: str
