"""Service layer for carts: business logic and validation.

Coordinates two repositories:
- ``CartRepository`` for cart state (find-or-create, persist).
- ``ProductRepository`` to validate products exist, read live prices for
  totals, and check available stock.

Policy:
- One ACTIVE cart per user; the first ``add_item`` auto-creates it.
- POST/add increments quantity; PUT/update sets an absolute quantity.
- A resulting quantity may not exceed the product's available ``count``.
- "Discard" is a soft delete: the cart's status becomes DISCARDED but the
  record is kept.
"""

from __future__ import annotations

from app.core.clock import now_iso
from app.models.cart import Cart, CartItem, CartItemView, CartStatus, CartView
from app.repositories.cart_repository import CartRepository
from app.repositories.product_repository import ProductRepository
from app.services.product_service import ProductNotFoundError


class CartNotFoundError(Exception):
    """Raised when a user's active cart (or a line item) does not exist (HTTP 404)."""


class CartValidationError(Exception):
    """Raised on semantically invalid cart input (HTTP 422)."""


class InsufficientStockError(Exception):
    """Raised when requested quantity exceeds available stock (HTTP 409)."""


class CartService:
    def __init__(
        self,
        cart_repository: CartRepository,
        product_repository: ProductRepository,
    ) -> None:
        self._carts = cart_repository
        self._products = product_repository

    # --- reads ---

    def get_active_cart(self, user_id: int) -> CartView:
        cart = self._carts.get_active_for_user(user_id)
        if cart is None:
            raise CartNotFoundError(f"No active cart for user {user_id}.")
        return self._to_view(cart)

    # --- writes ---

    def add_item(self, user_id: int, product_id: int, quantity: int) -> CartView:
        """Add a product to the user's active cart (find-or-create), or increase
        its quantity if already present."""
        product = self._products.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product with id {product_id} not found.")

        cart = self._carts.get_active_for_user(user_id)
        if cart is None:
            cart = self._carts.create(user_id)

        existing = self._find_item(cart, product_id)
        new_quantity = quantity + (existing.quantity if existing else 0)
        self._ensure_stock(product.count, new_quantity, product_id)

        if existing:
            existing.quantity = new_quantity
        else:
            cart.items.append(CartItem(product_id=product_id, quantity=new_quantity))

        return self._touch_and_save(cart)

    def update_item_quantity(self, user_id: int, product_id: int, quantity: int) -> CartView:
        """Set the absolute quantity of a product already in the active cart."""
        cart = self._require_active_cart(user_id)

        existing = self._find_item(cart, product_id)
        if existing is None:
            raise CartNotFoundError(
                f"Product {product_id} is not in user {user_id}'s active cart."
            )

        product = self._products.get_by_id(product_id)
        if product is None:
            raise ProductNotFoundError(f"Product with id {product_id} not found.")
        self._ensure_stock(product.count, quantity, product_id)

        existing.quantity = quantity
        return self._touch_and_save(cart)

    def remove_item(self, user_id: int, product_id: int) -> CartView:
        """Remove a product from the user's active cart."""
        cart = self._require_active_cart(user_id)

        existing = self._find_item(cart, product_id)
        if existing is None:
            raise CartNotFoundError(
                f"Product {product_id} is not in user {user_id}'s active cart."
            )

        cart.items = [item for item in cart.items if item.product_id != product_id]
        return self._touch_and_save(cart)

    def discard_cart(self, user_id: int) -> CartView:
        """Soft-delete the user's active cart (status -> DISCARDED)."""
        cart = self._require_active_cart(user_id)
        cart.status = CartStatus.DISCARDED
        return self._touch_and_save(cart)

    # --- helpers ---

    def _require_active_cart(self, user_id: int) -> Cart:
        cart = self._carts.get_active_for_user(user_id)
        if cart is None:
            raise CartNotFoundError(f"No active cart for user {user_id}.")
        return cart

    @staticmethod
    def _find_item(cart: Cart, product_id: int) -> CartItem | None:
        for item in cart.items:
            if item.product_id == product_id:
                return item
        return None

    @staticmethod
    def _ensure_stock(available: int, requested: int, product_id: int) -> None:
        if requested > available:
            raise InsufficientStockError(
                f"Insufficient stock for product {product_id}: "
                f"requested {requested}, available {available}."
            )

    def _touch_and_save(self, cart: Cart) -> CartView:
        cart.updated_at = now_iso()
        saved = self._carts.save(cart)
        return self._to_view(saved)

    def _to_view(self, cart: Cart) -> CartView:
        """Join each line item with the live catalog to build a response view."""
        item_views: list[CartItemView] = []
        total_items = 0
        total_amount = 0.0

        for item in cart.items:
            product = self._products.get_by_id(item.product_id)
            # Live price/name; fall back gracefully if a product was removed
            # from the catalog after it was added to the cart.
            name = product.name if product else f"(unknown product {item.product_id})"
            unit_price = product.price if product else 0.0
            subtotal = round(unit_price * item.quantity, 2)

            item_views.append(
                CartItemView(
                    product_id=item.product_id,
                    name=name,
                    unit_price=unit_price,
                    quantity=item.quantity,
                    subtotal=subtotal,
                )
            )
            total_items += item.quantity
            total_amount += subtotal

        return CartView(
            id=cart.id,
            user_id=cart.user_id,
            status=cart.status,
            items=item_views,
            total_items=total_items,
            total_amount=round(total_amount, 2),
            created_at=cart.created_at,
            updated_at=cart.updated_at,
        )
