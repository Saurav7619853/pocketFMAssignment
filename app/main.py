"""FastAPI application entry point.

Run locally with:
    uvicorn app.main:app --reload

Then open http://127.0.0.1:8000/docs for the interactive API docs.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.controllers import (
    cart_controller,
    order_controller,
    payment_controller,
    product_controller,
)
from app.core.dependencies import (
    get_cart_service,
    get_order_service,
    get_product_service,
)

app = FastAPI(
    title="E-Commerce Platform",
    version="0.1.0",
    description="Basic e-commerce backend. Features: product search, shopping cart, orders, payments.",
)

app.include_router(product_controller.router)
app.include_router(cart_controller.router)
app.include_router(order_controller.router)
app.include_router(payment_controller.router)


@app.on_event("startup")
def _warm_up() -> None:
    # Eagerly construct the shared repositories/services so the stores are
    # loaded (and seeded if needed) before the first request arrives.
    get_product_service()
    get_cart_service()
    get_order_service()


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
