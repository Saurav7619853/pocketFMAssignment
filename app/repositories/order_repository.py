"""Repository layer for orders.

In-memory ``dict[int, Order]`` keyed by order id (O(1) by-id access) with an
auto-increment id counter, persisted to orders.json so state survives restarts.
Mirrors the load/persist pattern used by the product and cart repositories.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core import persistence
from app.core.clock import now_iso
from app.models.order import Order, OrderStatus


class OrderRepository:
    def __init__(self, data_path: Optional[Path] = None) -> None:
        self._data_path = data_path or persistence.ORDERS_PATH
        self._orders: dict[int, Order] = {}
        self._next_id: int = 1
        self._load()

    def _load(self) -> None:
        raw = persistence.load_orders(self._data_path)
        self._orders = {}
        max_id = 0
        for item in raw:
            order = Order(**item)
            self._orders[order.id] = order
            max_id = max(max_id, order.id)
        self._next_id = max_id + 1

    def _persist(self) -> None:
        persistence.save_orders(
            [o.model_dump() for o in self._orders.values()],
            self._data_path,
        )

    def get_by_id(self, order_id: int) -> Optional[Order]:
        return self._orders.get(order_id)

    def list_by_user(self, user_id: int) -> list[Order]:
        return [o for o in self._orders.values() if o.user_id == user_id]

    def create(self, cart_id: int, user_id: int, amount: float) -> Order:
        timestamp = now_iso()
        order = Order(
            id=self._next_id,
            cart_id=cart_id,
            user_id=user_id,
            amount=amount,
            status=OrderStatus.INITIATED,
            payment_id=None,
            created_at=timestamp,
            updated_at=timestamp,
        )
        self._next_id += 1
        self._orders[order.id] = order
        self._persist()
        return order

    def save(self, order: Order) -> Order:
        self._orders[order.id] = order
        self._persist()
        return order
