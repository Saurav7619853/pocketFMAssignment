"""Shared dependency wiring.

Repositories are created once (lru_cache) and reused across requests so the
in-memory stores are shared. The product repository is shared between the
product and cart services so both see the same catalog.
"""

from __future__ import annotations

from functools import lru_cache

from app.payments.factory import PaymentStrategyFactory, default_factory
from app.repositories.cart_repository import CartRepository
from app.repositories.order_repository import OrderRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.product_repository import ProductRepository
from app.services.cart_service import CartService
from app.services.order_service import OrderService
from app.services.payment_service import PaymentService
from app.services.product_service import ProductService


@lru_cache(maxsize=1)
def get_product_repository() -> ProductRepository:
    return ProductRepository()


@lru_cache(maxsize=1)
def get_product_service() -> ProductService:
    return ProductService(get_product_repository())


@lru_cache(maxsize=1)
def get_cart_repository() -> CartRepository:
    return CartRepository()


@lru_cache(maxsize=1)
def get_cart_service() -> CartService:
    return CartService(get_cart_repository(), get_product_repository())


@lru_cache(maxsize=1)
def get_order_repository() -> OrderRepository:
    return OrderRepository()


@lru_cache(maxsize=1)
def get_payment_repository() -> PaymentRepository:
    return PaymentRepository()


@lru_cache(maxsize=1)
def get_payment_strategy_factory() -> PaymentStrategyFactory:
    # Factory pre-loaded with the built-in CARD and UPI strategies.
    return default_factory()


@lru_cache(maxsize=1)
def get_payment_service() -> PaymentService:
    return PaymentService(get_payment_repository(), get_payment_strategy_factory())


@lru_cache(maxsize=1)
def get_order_service() -> OrderService:
    return OrderService(
        get_order_repository(),
        get_cart_repository(),
        get_product_repository(),
        get_payment_service(),
    )
