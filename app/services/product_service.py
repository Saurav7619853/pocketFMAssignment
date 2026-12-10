"""Service layer for products: business logic and input validation.

The controller passes raw query parameters here. The service validates them,
normalizes pagination, delegates to the repository, and assembles the
``ProductSearchResult``. Keeping this logic out of the controller and repository
keeps each layer focused.
"""

from __future__ import annotations

from typing import Optional

from app.models.product import Product, ProductSearchResult
from app.repositories.product_repository import ProductRepository

# Pagination bounds.
DEFAULT_LIMIT = 20
MAX_LIMIT = 100
MIN_LIMIT = 1


class ValidationError(Exception):
    """Raised when inputs are semantically invalid (maps to HTTP 422)."""


class ProductNotFoundError(Exception):
    """Raised when a product id does not exist (maps to HTTP 404)."""


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def get_product(self, product_id: int) -> Product:
        product = self._repository.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product with id {product_id} not found.")
        return product

    def search_products(
        self,
        q: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock: Optional[bool] = None,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> ProductSearchResult:
        # --- validate prices ---
        if min_price is not None and min_price < 0:
            raise ValidationError("min_price must be non-negative.")
        if max_price is not None and max_price < 0:
            raise ValidationError("max_price must be non-negative.")
        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise ValidationError("min_price must be less than or equal to max_price.")

        # --- normalize pagination ---
        if offset < 0:
            raise ValidationError("offset must be non-negative.")
        limit = self._clamp_limit(limit)

        items, total = self._repository.search(
            q=q,
            min_price=min_price,
            max_price=max_price,
            in_stock=in_stock,
            limit=limit,
            offset=offset,
        )
        return ProductSearchResult(items=items, total=total, limit=limit, offset=offset)

    @staticmethod
    def _clamp_limit(limit: int) -> int:
        return max(MIN_LIMIT, min(limit, MAX_LIMIT))
