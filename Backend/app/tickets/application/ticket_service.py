import base64
import secrets
import time
from datetime import datetime

import pyotp
from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.events.domain.entities import Event, EventZone, PricingTier
from app.tickets.domain.entities import Ticket


def buy_ticket(db: Session, event_id: int, user_id: int, zone_id: int):
    event = db.query(Event).filter(Event.id == event_id).first()

    if not event:
        raise HTTPException(
            status_code=404,
            detail="El evento solicitado no existe."
        )

    zone = db.query(EventZone).filter(
        EventZone.id == zone_id,
        EventZone.event_id == event_id
    ).first()

    if not zone:
        raise HTTPException(
            status_code=404,
            detail="La zona seleccionada no existe para este evento."
        )

    user_tickets_count = db.query(Ticket).filter(
        Ticket.event_id == event_id,
        Ticket.user_id == user_id
    ).count()

    if user_tickets_count >= (event.max_tickets_per_user or 4):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Has alcanzado el límite máximo de "
                f"{event.max_tickets_per_user} entradas para este evento."
            )
        )

    now = datetime.utcnow()

    if event.start_presale_date and now < event.start_presale_date:
        raise HTTPException(
            status_code=400,
            detail="La venta aún no ha comenzado."
        )

    if event.end_publish_date and now > event.end_publish_date:
        raise HTTPException(
            status_code=400,
            detail="La venta para este evento ha finalizado."
        )

    active_tier = None

    tiers = db.query(PricingTier).filter(
        PricingTier.zone_id == zone_id,
        PricingTier.is_active.is_(True)
    ).order_by(PricingTier.price.asc()).all()

    for tier in tiers:
        sold_in_tier = db.query(Ticket).filter(
            Ticket.zone_id == zone_id,
            Ticket.price_paid == tier.price
        ).count()

        if sold_in_tier < tier.stock_limit:
            active_tier = tier
            break

    if not active_tier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "¡Sold Out! No hay fases de precio disponibles "
                "con stock para esta zona."
            )
        )

    new_ticket = Ticket(
        event_id=event_id,
        user_id=user_id,
        zone_id=zone_id,
        price_paid=active_tier.price,
        qr_seed=secrets.token_hex(16)
    )

    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    return new_ticket


def get_my_tickets(db: Session, user_id: int):
    return db.query(Ticket).filter(
        Ticket.user_id == user_id
    ).all()


QR_TOKEN_INTERVAL_SECONDS = 30


def _get_ticket_totp(ticket: Ticket):
    b32_seed = base64.b32encode(ticket.qr_seed.encode()).decode()

    return pyotp.TOTP(
        b32_seed,
        interval=QR_TOKEN_INTERVAL_SECONDS
    )


def get_dynamic_qr_token(db: Session, ticket_code: str, user_id: int):
    ticket = db.query(Ticket).filter(
        Ticket.ticket_code == ticket_code,
        Ticket.user_id == user_id
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket no encontrado."
        )

    if ticket.is_used:
        raise HTTPException(
            status_code=409,
            detail="Este ticket ya fue utilizado."
        )

    totp = _get_ticket_totp(ticket)
    dynamic_token = totp.now()

    expires_in = QR_TOKEN_INTERVAL_SECONDS - (
        int(time.time()) % QR_TOKEN_INTERVAL_SECONDS
    )

    return {
        "dynamic_token": dynamic_token,
        "expires_in": expires_in,
        "qr_payload": f"{ticket.ticket_code}|{dynamic_token}"
    }


def validate_dynamic_ticket(
    db: Session,
    ticket_code: str,
    dynamic_token: str
):
    ticket = db.query(Ticket).filter(
        Ticket.ticket_code == ticket_code
    ).first()

    if not ticket:
        raise HTTPException(
            status_code=404,
            detail="Ticket no encontrado."
        )

    totp = _get_ticket_totp(ticket)

    if not totp.verify(dynamic_token, valid_window=0):
        raise HTTPException(
            status_code=401,
            detail="Código dinámico inválido o expirado."
        )

    result = db.execute(
        update(Ticket)
        .where(
            Ticket.id == ticket.id,
            Ticket.is_used.is_(False)
        )
        .values(is_used=True)
    )

    if result.rowcount != 1:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Este ticket ya fue utilizado."
        )

    db.commit()

    event = db.query(Event).filter(
        Event.id == ticket.event_id
    ).first()

    zone = db.query(EventZone).filter(
        EventZone.id == ticket.zone_id
    ).first()

    return {
        "status": "SUCCESS",
        "message": "ACCESO AUTORIZADO",
        "ticket": {
            "event": event.name if event else "Desconocido",
            "zone": zone.name if zone else "Desconocido",
            "price": ticket.price_paid
        },
        "validation_time": datetime.utcnow()
    }


def seed_authorized_people(db: Session):
    from app.auth.domain.entities import AuthorizedPerson
    import random

    db.query(AuthorizedPerson).delete()

    first_names = [
        "Juan", "Maria", "Jose", "Ana", "Luis", "Carmen", "Pedro",
        "Laura", "Carlos", "Elena", "Diego", "Sofia", "Javier",
        "Lucia", "Manuel", "Isabel", "Ricardo", "Claudia",
        "Fernando", "Marta"
    ]

    last_names = [
        "Garcia", "Rodriguez", "Lopez", "Martinez", "Gonzalez",
        "Perez", "Sanchez", "Ramirez", "Torres", "Flores",
        "Rivera", "Gomez", "Diaz", "Cruz", "Morales", "Ortiz",
        "Gutierrez", "Reyes", "Ruiz", "Alvarez"
    ]

    count = 0

    for _ in range(100):
        dni = str(random.randint(10000000, 99999999))

        while db.query(AuthorizedPerson).filter(
            AuthorizedPerson.dni == dni
        ).first():
            dni = str(random.randint(10000000, 99999999))

        full_name = (
            f"{random.choice(first_names)} "
            f"{random.choice(last_names)}"
        )

        person = AuthorizedPerson(
            dni=dni,
            full_name=full_name
        )

        db.add(person)
        count += 1

    db.commit()

    return {
        "message": f"Successfully added {count} authorized people!"
    }


def list_authorized_people(db: Session):
    from app.auth.domain.entities import AuthorizedPerson

    return db.query(AuthorizedPerson).limit(10).all()