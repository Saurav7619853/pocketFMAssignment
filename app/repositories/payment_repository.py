"""Repository layer for payments.

In-memory ``dict[int, Payment]`` keyed by payment id, plus an
``idempotency_id -> payment_id`` index for O(1) replay detection. Auto-increment
ids; persisted to payments.json so state survives restarts.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from app.core import persistence
from app.core.clock import now_iso
from app.models.payment import Payment, PaymentStatus, PaymentType


class PaymentRepository:
    def __init__(self, data_path: Optional[Path] = None) -> None:
        self._data_path = data_path or persistence.PAYMENTS_PATH
        self._payments: dict[int, Payment] = {}
        self._by_idempotency: dict[str, int] = {}
        self._next_id: int = 1
        self._load()

    def _load(self) -> None:
        raw = persistence.load_payments(self._data_path)
        self._payments = {}
        self._by_idempotency = {}
        max_id = 0
        for item in raw:
            payment = Payment(**item)
            self._payments[payment.id] = payment
            self._by_idempotency[payment.idempotency_id] = payment.id
            max_id = max(max_id, payment.id)
        self._next_id = max_id + 1

    def _persist(self) -> None:
        persistence.save_payments(
            [p.model_dump() for p in self._payments.values()],
            self._data_path,
        )

    def get_by_id(self, payment_id: int) -> Optional[Payment]:
        return self._payments.get(payment_id)

    def get_by_idempotency(self, idempotency_id: str) -> Optional[Payment]:
        payment_id = self._by_idempotency.get(idempotency_id)
        if payment_id is None:
            return None
        return self._payments.get(payment_id)

    def create(
        self,
        idempotency_id: str,
        payment_type: PaymentType,
        order_id: int,
        amount: float,
    ) -> Payment:
        timestamp = now_iso()
        payment = Payment(
            id=self._next_id,
            idempotency_id=idempotency_id,
            mode=payment_type.value,
            payment_type=payment_type,
            order_id=order_id,
            amount=amount,
            status=PaymentStatus.PENDING,
            gateway_reference=None,
            created_at=timestamp,
            updated_at=timestamp,
        )
        self._next_id += 1
        self._payments[payment.id] = payment
        self._by_idempotency[idempotency_id] = payment.id
        self._persist()
        return payment

    def save(self, payment: Payment) -> Payment:
        self._payments[payment.id] = payment
        self._by_idempotency[payment.idempotency_id] = payment.id
        self._persist()
        return payment
