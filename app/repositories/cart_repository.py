"""Repository layer for carts.

Owns the in-memory cart store and all storage access. Two data structures:

- ``self._carts: dict[int, Cart]`` keyed by cart id -> O(1) by-id access.
- ``self._active_cart_by_user: dict[int, int]`` userId -> the id of that user's
  ACTIVE cart -> O(1) "find the user's active cart". A cart is in this index
  only while its status is ACTIVE; checkout/discard removes it.

Ids are auto-incremented via ``self._next_id``. State is persisted to
carts.json so it survives restarts (see app/core/persistence.py).
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core import persistence
from app.models.cart import Cart, CartStatus
from app.core.clock import now_iso


class CartRepository:
    def __init__(self, data_path: Optional[Path] = None) -> None:
        self._data_path = data_path or persistence.CARTS_PATH
        self._carts: dict[int, Cart] = {}
        self._active_cart_by_user: dict[int, int] = {}
        self._next_id: int = 1
        self._load()

    def _load(self) -> None:
        """Rebuild the in-memory dict, active index, and next id from JSON."""
        raw = persistence.load_carts(self._data_path)
        self._carts = {}
        self._active_cart_by_user = {}
        max_id = 0
        for item in raw:
            cart = Cart(**item)
            self._carts[cart.id] = cart
            max_id = max(max_id, cart.id)
            if cart.status == CartStatus.ACTIVE:
                self._active_cart_by_user[cart.user_id] = cart.id
        self._next_id = max_id + 1

    def _persist(self) -> None:
        """Write the current in-memory carts back to disk."""
        persistence.save_carts(
            [c.model_dump() for c in self._carts.values()],
            self._data_path,
        )

    def get_by_id(self, cart_id: int) -> Optional[Cart]:
        return self._carts.get(cart_id)

    def get_active_for_user(self, user_id: int) -> Optional[Cart]:
        cart_id = self._active_cart_by_user.get(user_id)
        if cart_id is None:
            return None
        return self._carts.get(cart_id)

    def create(self, user_id: int) -> Cart:
        """Create a new ACTIVE cart for the user and persist it."""
        timestamp = now_iso()
        cart = Cart(
            id=self._next_id,
            user_id=user_id,
            items=[],
            status=CartStatus.ACTIVE,
            created_at=timestamp,
            updated_at=timestamp,
        )
        self._next_id += 1
        self._carts[cart.id] = cart
        self._active_cart_by_user[user_id] = cart.id
        self._persist()
        return cart

    def save(self, cart: Cart) -> Cart:
        """Upsert a cart and persist. Maintains the active index by status."""
        self._carts[cart.id] = cart
        if cart.status == CartStatus.ACTIVE:
            self._active_cart_by_user[cart.user_id] = cart.id
        else:
            # No longer active: drop it from the active index (only if it was
            # the one registered for this user).
            if self._active_cart_by_user.get(cart.user_id) == cart.id:
                del self._active_cart_by_user[cart.user_id]
        self._persist()
        return cart
