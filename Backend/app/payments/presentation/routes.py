from fastapi import APIRouter, Depends, Path, Query, Request, status
from sqlalchemy.orm import Session

from app.auth.domain.entities import User
from app.payments.application import payment_service
from app.payments.domain.entities import PaymentStatus
from app.payments.schemas.request import (
    PaymentIntentCreate,
    PaymentIntentResponse,
)
from shared.database.connection import get_db
from shared.security.dependencies import (
    get_current_user,
    require_operator,
)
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
    "/operator/intents",
    response_model=list[PaymentIntentResponse],
    summary="Listar órdenes de pago para operador"
)
def list_operator_payment_intents(
    payment_status: PaymentStatus | None = Query(
        default=None,
        alias="status"
    ),
    db: Session = Depends(get_db),
    operator: User = Depends(require_operator)
):
    return payment_service.list_payment_intents_for_operator(
        db=db,
        payment_status=payment_status
    )


@router.post(
    "/operator/intents/{reference}/detect",
    response_model=PaymentIntentResponse,
    summary="Simular detección de pago Sandbox"
)
@limiter.limit("20/minute")
def detect_sandbox_payment(
    request: Request,
    reference: str = Path(
        ...,
        min_length=16,
        max_length=16,
        pattern=r"^ECP-[A-F0-9]{12}$"
    ),
    db: Session = Depends(get_db),
    operator: User = Depends(require_operator)
):
    return payment_service.simulate_payment_detection(
        db=db,
        reference=reference
    )


@router.post(
    "/operator/intents/{reference}/confirmations",
    response_model=PaymentIntentResponse,
    summary="Avanzar una confirmación Sandbox"
)
@limiter.limit("20/minute")
def advance_sandbox_confirmation(
    request: Request,
    reference: str = Path(
        ...,
        min_length=16,
        max_length=16,
        pattern=r"^ECP-[A-F0-9]{12}$"
    ),
    db: Session = Depends(get_db),
    operator: User = Depends(require_operator)
):
    return payment_service.advance_payment_confirmation(
        db=db,
        reference=reference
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