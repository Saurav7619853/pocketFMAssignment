"""JSON-file persistence helpers for the product catalog.

Data lives in memory at runtime (see the repository layer). This module is the
only place that touches the filesystem: it loads products from a JSON file on
startup and writes them back when the catalog changes (add/update/remove,
wired for future increments).
"""

from __future__ import annotations

import json
from pathlib import Path

# Default location of the persisted catalog: app/data/products.json
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "products.json"

# Default location of the persisted carts: app/data/carts.json
CARTS_PATH = Path(__file__).resolve().parent.parent / "data" / "carts.json"

# Default location of the persisted orders: app/data/orders.json
ORDERS_PATH = Path(__file__).resolve().parent.parent / "data" / "orders.json"

# Default location of the persisted payments: app/data/payments.json
PAYMENTS_PATH = Path(__file__).resolve().parent.parent / "data" / "payments.json"

# Built-in seed catalog used the first time the app runs (no JSON file yet).
SEED_PRODUCTS: list[dict] = [
    {"id": 1, "name": "iPhone 15 Pro", "price": 999.0, "count": 25},
    {"id": 2, "name": "iPhone 15", "price": 799.0, "count": 40},
    {"id": 3, "name": "Samsung Galaxy S24", "price": 899.0, "count": 0},
    {"id": 4, "name": "Google Pixel 9", "price": 699.0, "count": 15},
    {"id": 5, "name": "OnePlus 12", "price": 649.0, "count": 8},
    {"id": 6, "name": "Sony WH-1000XM5 Headphones", "price": 349.0, "count": 50},
    {"id": 7, "name": "Apple AirPods Pro", "price": 249.0, "count": 0},
    {"id": 8, "name": "iPad Air", "price": 599.0, "count": 12},
    {"id": 9, "name": "MacBook Air M3", "price": 1099.0, "count": 7},
    {"id": 10, "name": "Dell XPS 13 Laptop", "price": 1199.0, "count": 5},
]


def load_products(path: Path = DATA_PATH) -> list[dict]:
    """Return the persisted product list.

    If the file does not exist yet, seed it with ``SEED_PRODUCTS``, write that
    seed to disk, and return it.
    """
    if not path.exists():
        save_products(SEED_PRODUCTS, path)
        return list(SEED_PRODUCTS)

    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_products(products: list[dict], path: Path = DATA_PATH) -> None:
    """Persist the in-memory catalog back to the JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(products, fh, indent=2)


def load_carts(path: Path = CARTS_PATH) -> list[dict]:
    """Return the persisted cart list.

    Unlike products, carts have no seed: a fresh install simply starts with an
    empty cart store. Returns ``[]`` when the file does not exist yet.
    """
    if not path.exists():
        return []

    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_carts(carts: list[dict], path: Path = CARTS_PATH) -> None:
    """Persist the in-memory carts back to the JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(carts, fh, indent=2)


def load_orders(path: Path = ORDERS_PATH) -> list[dict]:
    """Return the persisted order list (``[]`` when the file is missing)."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_orders(orders: list[dict], path: Path = ORDERS_PATH) -> None:
    """Persist the in-memory orders back to the JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(orders, fh, indent=2)


def load_payments(path: Path = PAYMENTS_PATH) -> list[dict]:
    """Return the persisted payment list (``[]`` when the file is missing)."""
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def save_payments(payments: list[dict], path: Path = PAYMENTS_PATH) -> None:
    """Persist the in-memory payments back to the JSON file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        json.dump(payments, fh, indent=2)
