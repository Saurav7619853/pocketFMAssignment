"""Repository layer for products.

Owns the in-memory data structure and all storage access. The primary store is
a ``dict[int, Product]`` keyed by product id, which gives O(1) get / update /
delete by id -- the operations that matter most for the upcoming cart and order
features.

Search by name is a case-insensitive substring match. Substring matching is
inherently an O(N) scan over the catalog; for a basic platform this is fine.
If prefix autocomplete or full-text search is needed later, a trie or an
inverted index can be layered on top of this same dict without changing the
public interface.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core import persistence
from app.models.product import Product


class ProductRepository:
    def __init__(self, data_path: Optional[Path] = None) -> None:
        self._data_path = data_path or persistence.DATA_PATH
        # Primary store: id -> Product (O(1) by-id access).
        self._products: dict[int, Product] = {}
        self._load()

    def _load(self) -> None:
        """Load the persisted catalog into the in-memory dict."""
        raw = persistence.load_products(self._data_path)
        self._products = {item["id"]: Product(**item) for item in raw}

    def _persist(self) -> None:
        """Write the current in-memory catalog back to disk."""
        persistence.save_products(
            [p.model_dump() for p in self._products.values()],
            self._data_path,
        )

    def get_by_id(self, product_id: int) -> Optional[Product]:
        return self._products.get(product_id)

    def list_all(self) -> list[Product]:
        return list(self._products.values())

    def save(self, product: Product) -> Product:
        """Upsert a product and persist (used e.g. for stock decrements)."""
        self._products[product.id] = product
        self._persist()
        return product

    def search(
        self,
        q: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        in_stock: Optional[bool] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[Product], int]:
        """Filter, sort, and paginate the catalog.

        Returns a tuple of ``(page_items, total_matches)`` where ``total_matches``
        is the count of all products matching the filters, ignoring pagination.
        """
        needle = q.lower().strip() if q else None

        matches: list[Product] = []
        for product in self._products.values():
            if needle and needle not in product.name.lower():
                continue
            if min_price is not None and product.price < min_price:
                continue
            if max_price is not None and product.price > max_price:
                continue
            if in_stock is not None and product.in_stock != in_stock:
                continue
            matches.append(product)

        # Stable, deterministic ordering by name (then id as tie-breaker).
        matches.sort(key=lambda p: (p.name.lower(), p.id))

        total = len(matches)
        page = matches[offset: offset + limit]
        return page, total
