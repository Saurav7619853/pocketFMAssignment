"""Pydantic models for the product domain.

These mirror the `product (id, name, price, count)` entity from the problem
statement. `count` represents the available stock; a product is considered
"in stock" when `count > 0`.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class Product(BaseModel):
    """A single product in the catalog."""

    id: int = Field(..., description="Unique product identifier.")
    name: str = Field(..., description="Display name of the product.")
    price: float = Field(..., ge=0, description="Unit price, must be non-negative.")
    count: int = Field(..., ge=0, description="Available stock count.")

    @property
    def in_stock(self) -> bool:
        return self.count > 0


class ProductSearchResult(BaseModel):
    """Paginated search/browse response."""

    items: list[Product] = Field(default_factory=list, description="Matching products for this page.")
    total: int = Field(..., ge=0, description="Total number of products matching the query (ignoring pagination).")
    limit: int = Field(..., ge=1, description="Page size used for this response.")
    offset: int = Field(..., ge=0, description="Number of items skipped before this page.")
