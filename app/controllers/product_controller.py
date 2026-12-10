"""Controller layer for products: HTTP endpoints only.

Parses/validates query params via FastAPI, delegates to the service, and maps
domain errors to HTTP status codes. No business logic lives here.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Path, Query

from app.core.dependencies import get_product_service
from app.models.product import Product, ProductSearchResult
from app.services.product_service import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    MIN_LIMIT,
    ProductNotFoundError,
    ProductService,
    ValidationError,
)

router = APIRouter(prefix="/products", tags=["products"])


@router.get("/search", response_model=ProductSearchResult)
def search_products(
    q: Optional[str] = Query(None, description="Case-insensitive substring to match against the product name."),
    min_price: Optional[float] = Query(None, ge=0, description="Minimum price (inclusive)."),
    max_price: Optional[float] = Query(None, ge=0, description="Maximum price (inclusive)."),
    in_stock: Optional[bool] = Query(None, description="If true, only in-stock products; if false, only out-of-stock."),
    limit: int = Query(DEFAULT_LIMIT, ge=MIN_LIMIT, le=MAX_LIMIT, description="Page size."),
    offset: int = Query(0, ge=0, description="Number of items to skip."),
    service: ProductService = Depends(get_product_service),
) -> ProductSearchResult:
    try:
        return service.search_products(
            q=q,
            min_price=min_price,
            max_price=max_price,
            in_stock=in_stock,
            limit=limit,
            offset=offset,
        )
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("", response_model=ProductSearchResult)
def list_products(
    limit: int = Query(DEFAULT_LIMIT, ge=MIN_LIMIT, le=MAX_LIMIT, description="Page size."),
    offset: int = Query(0, ge=0, description="Number of items to skip."),
    service: ProductService = Depends(get_product_service),
) -> ProductSearchResult:
    """Browse the full catalog (paginated)."""
    try:
        return service.search_products(limit=limit, offset=offset)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/{product_id}", response_model=Product)
def get_product(
    product_id: int = Path(..., ge=1, description="Product id."),
    service: ProductService = Depends(get_product_service),
) -> Product:
    try:
        return service.get_product(product_id)
    except ProductNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
