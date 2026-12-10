"""Controller layer for carts: HTTP endpoints only.

Delegates to CartService and maps domain exceptions to HTTP status codes. No
business logic lives here.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.dependencies import get_cart_service
from app.models.cart import AddItemRequest, CartView, UpdateItemRequest
from app.services.cart_service import (
    CartNotFoundError,
    CartService,
    CartValidationError,
    InsufficientStockError,
)
from app.services.product_service import ProductNotFoundError

router = APIRouter(prefix="/carts", tags=["carts"])


def _handle(exc: Exception) -> HTTPException:
    """Map a service exception to the right HTTP error."""
    if isinstance(exc, (CartNotFoundError, ProductNotFoundError)):
        return HTTPException(status_code=404, detail=str(exc))
    if isinstance(exc, InsufficientStockError):
        return HTTPException(status_code=409, detail=str(exc))
    if isinstance(exc, CartValidationError):
        return HTTPException(status_code=422, detail=str(exc))
    raise exc


@router.get("/{user_id}", response_model=CartView)
def get_active_cart(
    user_id: int = Path(..., ge=1, description="Owner of the cart."),
    service: CartService = Depends(get_cart_service),
) -> CartView:
    try:
        return service.get_active_cart(user_id)
    except Exception as exc:  # noqa: BLE001 - mapped to HTTP by _handle
        raise _handle(exc)


@router.post("/{user_id}/items", response_model=CartView)
def add_item(
    payload: AddItemRequest,
    user_id: int = Path(..., ge=1, description="Owner of the cart."),
    service: CartService = Depends(get_cart_service),
) -> CartView:
    try:
        return service.add_item(user_id, payload.product_id, payload.quantity)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)


@router.put("/{user_id}/items/{product_id}", response_model=CartView)
def update_item_quantity(
    payload: UpdateItemRequest,
    user_id: int = Path(..., ge=1, description="Owner of the cart."),
    product_id: int = Path(..., ge=1, description="Product line item to update."),
    service: CartService = Depends(get_cart_service),
) -> CartView:
    try:
        return service.update_item_quantity(user_id, product_id, payload.quantity)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)


@router.delete("/{user_id}/items/{product_id}", response_model=CartView)
def remove_item(
    user_id: int = Path(..., ge=1, description="Owner of the cart."),
    product_id: int = Path(..., ge=1, description="Product line item to remove."),
    service: CartService = Depends(get_cart_service),
) -> CartView:
    try:
        return service.remove_item(user_id, product_id)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)


@router.post("/{user_id}/discard", response_model=CartView)
def discard_cart(
    user_id: int = Path(..., ge=1, description="Owner of the cart."),
    service: CartService = Depends(get_cart_service),
) -> CartView:
    try:
        return service.discard_cart(user_id)
    except Exception as exc:  # noqa: BLE001
        raise _handle(exc)
