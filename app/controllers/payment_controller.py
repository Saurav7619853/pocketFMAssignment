"""Controller layer for payments: read-only endpoint.

Payments are created via the order's ``/pay`` endpoint; this router only
exposes payment lookups.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Path

from app.core.dependencies import get_payment_service
from app.models.payment import PaymentView
from app.services.payment_service import PaymentNotFoundError, PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.get("/{payment_id}", response_model=PaymentView)
def get_payment(
    payment_id: int = Path(..., ge=1, description="Payment id."),
    service: PaymentService = Depends(get_payment_service),
) -> PaymentView:
    try:
        payment = service.get_payment(payment_id)
    except PaymentNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return PaymentView(**payment.model_dump())
