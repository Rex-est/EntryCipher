from fastapi import APIRouter, Depends, Path, Request, status
from sqlalchemy.orm import Session

from app.auth.domain.entities import User
from app.payments.application import payment_service
from app.payments.schemas.request import (
    PaymentIntentCreate,
    PaymentIntentResponse,
)
from shared.database.connection import get_db
from shared.security.dependencies import get_current_user
from shared.security.rate_limit import limiter


router = APIRouter()


@router.post(
    "/intents",
    response_model=PaymentIntentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear una orden de pago Crypto Sandbox"
)
@limiter.limit("10/minute")
def create_payment_intent(
    request: Request,
    data: PaymentIntentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return payment_service.create_payment_intent(
        db=db,
        event_id=data.event_id,
        user_id=current_user.id,
        zone_id=data.zone_id
    )


@router.get(
    "/intents/{reference}",
    response_model=PaymentIntentResponse,
    summary="Consultar una orden de pago propia"
)
def get_payment_intent(
    reference: str = Path(
        ...,
        min_length=16,
        max_length=16,
        pattern=r"^ECP-[A-F0-9]{12}$"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return payment_service.get_payment_intent_for_user(
        db=db,
        reference=reference,
        user_id=current_user.id
    )