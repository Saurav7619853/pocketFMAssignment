"""Controller layer for orders: HTTP endpoints only.

Delegates to OrderService and maps domain exceptions (from the order, cart, and
payment layers) to HTTP status codes.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.core.dependencies import get_order_service
from app.models.order import OrderView, PlaceOrderRequest
from app.models.payment import PayOrderRequest
from app.payments.base import PaymentConfigError
from app.payments.factory import UnsupportedPaymentTypeError
from app.services.cart_service import InsufficientStockError
from app.services.order_service import (
    EmptyCartError,
    NoActiveCartError,
    OrderConflictError,
    OrderNotFoundError,
    OrderService,
)

router = APIRouter(prefix="/orders", tags=["orders"])


def _handle(exc: Exception) -> HTTPException:
    """Map a service/domain exception to the right HTTP error."""
    if isinstance(exc, (OrderNotFoundError, NoActiveCartError)):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, (OrderConflictError, InsufficientStockError)):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, (EmptyCartError, UnsupportedPaymentTypeError, PaymentConfigError)):
        return HTTPException(status_code=422, detail=str(exc))
    raise exc


@router.post("", response_model=OrderView)
def place_order(
    payload: PlaceOrderRequest,
    service: OrderService = Depends(get_order_service),
) -> OrderView:
    try:
        return service.place_order(payload.user_id)
    except Exception as exc:  # noqa: BLE001 - mapped to HTTP by _handle
        raise _handle(exc)


@router.get("", response_model=list[OrderView])
def list_orders(
    user_id: int = Query(..., ge=1, description="List orders for this user."),
    service: OrderService = Depends(get_order_service),
) -> list[OrderView]:
    return service.list_orders(user_id)


@router.get("/{order_id}", response_model=OrderView)
def get_order(
    order_id: int = Path(..., ge=1, description="Order id."),
    service: OrderService = Depends(get_order_service),
) -> OrderView:
    try:
        return service.get_order(order_id)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)


@router.post("/{order_id}/pay", response_model=OrderView)
def pay_order(
    payload: PayOrderRequest,
    order_id: int = Path(..., ge=1, description="Order id."),
    service: OrderService = Depends(get_order_service),
) -> OrderView:
    try:
        return service.pay_order(
            order_id,
            payload.payment_type,
            payload.config,
            payload.idempotency_id,
        )
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)


@router.post("/{order_id}/cancel", response_model=OrderView)
def cancel_order(
    order_id: int = Path(..., ge=1, description="Order id."),
    service: OrderService = Depends(get_order_service),
) -> OrderView:
    try:
        return service.cancel_order(order_id)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)
