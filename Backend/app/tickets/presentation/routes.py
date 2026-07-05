from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.domain.entities import User
from app.tickets.application import ticket_service
from app.tickets.schemas.request import (
    TicketPurchase,
    TicketResponse,
    TicketValidationRequest
)
from shared.database.connection import get_db
from shared.security.dependencies import (
    get_current_user,
    require_operator
)


router = APIRouter()


@router.post(
    "/buy",
    response_model=TicketResponse,
    summary="Comprar una entrada"
)
def purchase_ticket(
    data: TicketPurchase,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return ticket_service.buy_ticket(
        db,
        data.event_id,
        current_user.id,
        data.zone_id
    )


@router.get(
    "/my-tickets",
    response_model=List[TicketResponse],
    summary="Ver mis entradas compradas"
)
def list_my_tickets(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return ticket_service.get_my_tickets(db, current_user.id)


@router.post(
    "/validate",
    summary="Validar un QR dinámico y consumir el ticket"
)
def validate_qr(
    data: TicketValidationRequest,
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_operator)
):
    return ticket_service.validate_dynamic_ticket(
        db,
        data.ticket_code,
        data.dynamic_token
    )


@router.get(
    "/generate-qr/{ticket_code}",
    summary="Obtener código dinámico para el QR"
)
def get_qr_code(
    ticket_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return ticket_service.get_dynamic_qr_token(
        db,
        ticket_code,
        current_user.id
    )


@router.get(
    "/list-authorized",
    summary="Listar personas autorizadas para pruebas"
)
def list_authorized(
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_operator)
):
    return ticket_service.list_authorized_people(db)


@router.post(
    "/seed-authorized",
    summary="Cargar personas autorizadas para pruebas"
)
def seed_authorized(
    db: Session = Depends(get_db),
    staff_user: User = Depends(require_operator)
):
    return ticket_service.seed_authorized_people(db)