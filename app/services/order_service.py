"""Service layer for orders.

Coordinates the cart, product, order, and payment layers to implement the
two-step checkout:

1. ``place_order`` snapshots the active cart's total into a new INITIATED order
   and checks the cart out (so its items/amount are frozen).
2. ``pay_order`` re-validates stock, runs the payment via PaymentService, and
   moves the order to PLACED (decrementing stock) or CANCELLED.
"""

from __future__ import annotations

from typing import Any

from app.core.clock import now_iso
from app.models.cart import Cart, CartItemView, CartStatus
from app.models.order import Order, OrderStatus, OrderView
from app.models.payment import PaymentStatus, PaymentType
from app.repositories.cart_repository import CartRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.product_repository import ProductRepository
from app.services.cart_service import InsufficientStockError
from app.services.payment_service import PaymentService


class OrderNotFoundError(Exception):
    """Raised when an order id does not exist (HTTP 404)."""


class NoActiveCartError(Exception):
    """Raised when a user has no active cart to place an order from (HTTP 404)."""


class EmptyCartError(Exception):
    """Raised when trying to place an order from an empty cart (HTTP 422)."""


class OrderConflictError(Exception):
    """Raised when an order is in a state that forbids the operation (HTTP 409)."""


class OrderService:
    def __init__(
        self,
        order_repository: OrderRepository,
        cart_repository: CartRepository,
        product_repository: ProductRepository,
        payment_service: PaymentService,
    ) -> None:
        self._orders = order_repository
        self._carts = cart_repository
        self._products = product_repository
        self._payments = payment_service

    # --- reads ---

    def get_order(self, order_id: int) -> OrderView:
        return self._to_view(self._require_order(order_id))

    def list_orders(self, user_id: int) -> list[OrderView]:
        orders = self._orders.list_by_user(user_id)
        orders.sort(key=lambda o: o.id)
        return [self._to_view(o) for o in orders]

    # --- writes ---

    def place_order(self, user_id: int) -> OrderView:
        cart = self._carts.get_active_for_user(user_id)
        if cart is None:
            raise NoActiveCartError(f"No active cart for user {user_id}.")
        if not cart.items:
            raise EmptyCartError("Cannot place an order from an empty cart.")

        amount = self._cart_amount(cart)
        order = self._orders.create(cart_id=cart.id, user_id=user_id, amount=amount)

        # Freeze the cart so the order's items/amount are stable.
        cart.status = CartStatus.CHECKED_OUT
        cart.updated_at = now_iso()
        self._carts.save(cart)

        return self._to_view(order)

    def pay_order(
        self,
        order_id: int,
        payment_type: PaymentType,
        config: dict[str, Any],
        idempotency_id: str,
    ) -> OrderView:
        order = self._require_order(order_id)

        # Already settled: only an idempotent replay of the same payment is OK.
        if order.status in (OrderStatus.PLACED, OrderStatus.CANCELLED):
            if order.payment_id is not None:
                prior = self._payments.get_payment(order.payment_id)
                if prior.idempotency_id == idempotency_id:
                    return self._to_view(order)
            raise OrderConflictError(
                f"Order {order_id} is {order.status.value} and cannot be paid."
            )

        cart = self._carts.get_by_id(order.cart_id)
        if cart is None:
            raise OrderConflictError(f"Order {order_id} references a missing cart.")

        # Re-validate stock before charging (catalog may have changed).
        self._ensure_stock_available(cart)

        order.status = OrderStatus.INPROGRESS
        order.updated_at = now_iso()
        self._orders.save(order)

        payment = self._payments.process_payment(
            order_id=order.id,
            amount=order.amount,
            payment_type=payment_type,
            config=config,
            idempotency_id=idempotency_id,
        )
        order.payment_id = payment.id

        if payment.status == PaymentStatus.SUCCESS:
            self._decrement_stock(cart)
            order.status = OrderStatus.PLACED
        else:
            order.status = OrderStatus.CANCELLED

        order.updated_at = now_iso()
        self._orders.save(order)
        return self._to_view(order)

    def cancel_order(self, order_id: int) -> OrderView:
        order = self._require_order(order_id)
        if order.status not in (OrderStatus.INITIATED, OrderStatus.INPROGRESS):
            raise OrderConflictError(
                f"Order {order_id} is {order.status.value} and cannot be cancelled."
            )
        order.status = OrderStatus.CANCELLED
        order.updated_at = now_iso()
        self._orders.save(order)
        return self._to_view(order)

    # --- helpers ---

    def _require_order(self, order_id: int) -> Order:
        order = self._orders.get_by_id(order_id)
        if order is None:
            raise OrderNotFoundError(f"Order with id {order_id} not found.")
        return order

    def _cart_amount(self, cart: Cart) -> float:
        total = 0.0
        for item in cart.items:
            product = self._products.get_by_id(item.product_id)
            price = product.price if product else 0.0
            total += price * item.quantity
        return round(total, 2)

    def _ensure_stock_available(self, cart: Cart) -> None:
        for item in cart.items:
            product = self._products.get_by_id(item.product_id)
            available = product.count if product else 0
            if item.quantity > available:
                raise InsufficientStockError(
                    f"Insufficient stock for product {item.product_id}: "
                    f"requested {item.quantity}, available {available}."
                )

    def _decrement_stock(self, cart: Cart) -> None:
        for item in cart.items:
            product = self._products.get_by_id(item.product_id)
            if product is None:
                continue
            product.count -= item.quantity
            self._products.save(product)

    def _to_view(self, order: Order) -> OrderView:
        items: list[CartItemView] = []
        cart = self._carts.get_by_id(order.cart_id)
        if cart is not None:
            for item in cart.items:
                product = self._products.get_by_id(item.product_id)
                name = product.name if product else f"(unknown product {item.product_id})"
                unit_price = product.price if product else 0.0
                items.append(
                    CartItemView(
                        product_id=item.product_id,
                        name=name,
                        unit_price=unit_price,
                        quantity=item.quantity,
                        subtotal=round(unit_price * item.quantity, 2),
                    )
                )

        return OrderView(
            id=order.id,
            cart_id=order.cart_id,
            user_id=order.user_id,
            amount=order.amount,
            status=order.status,
            payment_id=order.payment_id,
            items=items,
            created_at=order.created_at,
            updated_at=order.updated_at,
        )
