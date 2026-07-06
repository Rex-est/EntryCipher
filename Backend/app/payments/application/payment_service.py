import secrets
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.auth.domain.entities import User
from app.core.config import settings
from app.events.domain.entities import Event, EventZone, PricingTier
from app.payments.domain.entities import (
    PaymentIntent,
    PaymentStatus,
    generate_payment_reference,
)
from app.tickets.domain.entities import Ticket


ACTIVE_RESERVATION_STATUSES = [
    PaymentStatus.PENDING,
    PaymentStatus.PAYMENT_DETECTED,
    PaymentStatus.CONFIRMING,
    PaymentStatus.CONFIRMED,
]

EXPIRABLE_PAYMENT_STATUSES = [
    PaymentStatus.PENDING,
    PaymentStatus.PAYMENT_DETECTED,
    PaymentStatus.CONFIRMING,
]


def expire_stale_payment_intents(
    db: Session,
    now: datetime
) -> None:
    db.query(PaymentIntent).filter(
        PaymentIntent.status.in_(EXPIRABLE_PAYMENT_STATUSES),
        PaymentIntent.expires_at <= now
    ).update(
        {"status": PaymentStatus.EXPIRED},
        synchronize_session=False
    )


def validate_sales_window(event: Event, now: datetime) -> None:
    if event.start_presale_date and now < event.start_presale_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La venta aún no ha comenzado."
        )

    if event.end_publish_date and now > event.end_publish_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La venta para este evento ha finalizado."
        )


def get_available_pricing_tier(
    db: Session,
    zone_id: int,
    now: datetime
) -> PricingTier:
    tiers = db.query(PricingTier).filter(
        PricingTier.zone_id == zone_id,
        PricingTier.is_active.is_(True)
    ).order_by(
        PricingTier.price.asc()
    ).with_for_update().all()

    for tier in tiers:
        issued_tickets = db.query(Ticket).filter(
            Ticket.zone_id == zone_id,
            Ticket.price_paid == tier.price
        ).count()

        reserved_payments = db.query(PaymentIntent).filter(
            PaymentIntent.pricing_tier_id == tier.id,
            PaymentIntent.status.in_(ACTIVE_RESERVATION_STATUSES),
            PaymentIntent.expires_at > now
        ).count()

        if issued_tickets + reserved_payments < tier.stock_limit:
            return tier

    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=(
            "¡Sold Out! No hay fases de precio disponibles "
            "para la zona seleccionada."
        )
    )


def create_payment_intent(
    db: Session,
    event_id: int,
    user_id: int,
    zone_id: int
) -> PaymentIntent:
    if not settings.payments_demo_mode:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SafeTicket Pay Sandbox no está habilitado."
        )

    now = datetime.utcnow()

    user = db.query(User).filter(
        User.id == user_id
    ).with_for_update().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Usuario no encontrado."
        )

    event = db.query(Event).filter(
        Event.id == event_id
    ).first()

    if not event:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El evento solicitado no existe."
        )

    zone = db.query(EventZone).filter(
        EventZone.id == zone_id,
        EventZone.event_id == event_id
    ).first()

    if not zone:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La zona seleccionada no existe para este evento."
        )

    validate_sales_window(event, now)
    expire_stale_payment_intents(db, now)

    issued_tickets = db.query(Ticket).filter(
        Ticket.event_id == event_id,
        Ticket.user_id == user_id
    ).count()

    active_payments = db.query(PaymentIntent).filter(
        PaymentIntent.event_id == event_id,
        PaymentIntent.user_id == user_id,
        PaymentIntent.status.in_(ACTIVE_RESERVATION_STATUSES),
        PaymentIntent.expires_at > now
    ).count()

    max_tickets = event.max_tickets_per_user or 4

    if issued_tickets + active_payments >= max_tickets:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Has alcanzado el límite máximo de "
                f"{max_tickets} entradas para este evento."
            )
        )

    active_tier = get_available_pricing_tier(db, zone_id, now)

    amount_pen = Decimal(str(active_tier.price)).quantize(
        Decimal("0.01")
    )

    exchange_rate = settings.crypto_usdt_pen_rate.quantize(
        Decimal("0.0001")
    )

    amount_usdt = (
        amount_pen / exchange_rate
    ).quantize(
        Decimal("0.000001"),
        rounding=ROUND_HALF_UP
    )

    reference = generate_payment_reference()

    payment = PaymentIntent(
        reference=reference,
        event_id=event_id,
        zone_id=zone_id,
        pricing_tier_id=active_tier.id,
        user_id=user_id,
        amount_pen=amount_pen,
        amount_usdt=amount_usdt,
        exchange_rate=exchange_rate,
        payment_address=f"sandbox://safeticket-pay/{reference}",
        expires_at=now + timedelta(
            minutes=settings.payment_expiry_minutes
        ),
        confirmations_required=settings.crypto_confirmations_required
    )

    db.add(payment)
    db.commit()
    db.refresh(payment)

    return payment


def get_payment_intent_for_user(
    db: Session,
    reference: str,
    user_id: int
) -> PaymentIntent:
    payment = db.query(PaymentIntent).filter(
        PaymentIntent.reference == reference,
        PaymentIntent.user_id == user_id
    ).first()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de pago no encontrada."
        )

    now = datetime.utcnow()

    if (
        payment.status in EXPIRABLE_PAYMENT_STATUSES
        and payment.expires_at <= now
    ):
        payment.status = PaymentStatus.EXPIRED
        db.commit()
        db.refresh(payment)

    return payment


def get_payment_intent_for_operator(
    db: Session,
    reference: str
) -> PaymentIntent:
    payment = db.query(PaymentIntent).filter(
        PaymentIntent.reference == reference
    ).first()

    if not payment:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Orden de pago no encontrada."
        )

    return payment


def expire_payment_if_needed(
    db: Session,
    payment: PaymentIntent,
    now: datetime
) -> PaymentIntent:
    if (
        payment.status in EXPIRABLE_PAYMENT_STATUSES
        and payment.expires_at <= now
    ):
        payment.status = PaymentStatus.EXPIRED
        db.commit()
        db.refresh(payment)

    return payment


def ensure_demo_mode_enabled() -> None:
    if not settings.payments_demo_mode:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="SafeTicket Pay Sandbox no está habilitado."
        )


def simulate_payment_detection(
    db: Session,
    reference: str
) -> PaymentIntent:
    ensure_demo_mode_enabled()

    payment = get_payment_intent_for_operator(db, reference)
    payment = expire_payment_if_needed(
        db,
        payment,
        datetime.utcnow()
    )

    if payment.status == PaymentStatus.EXPIRED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La orden de pago expiró."
        )

    if payment.status in [
        PaymentStatus.CANCELLED,
        PaymentStatus.REJECTED
    ]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La orden de pago no puede ser procesada."
        )

    if payment.status in [
        PaymentStatus.PAYMENT_DETECTED,
        PaymentStatus.CONFIRMING,
        PaymentStatus.CONFIRMED,
        PaymentStatus.TICKET_ISSUED
    ]:
        return payment

    payment.status = PaymentStatus.PAYMENT_DETECTED
    payment.detected_at = datetime.utcnow()
    payment.transaction_hash = (
        f"DEMO-{payment.reference}-{secrets.token_hex(8).upper()}"
    )

    db.commit()
    db.refresh(payment)

    return payment


def advance_payment_confirmation(
    db: Session,
    reference: str
) -> PaymentIntent:
    ensure_demo_mode_enabled()

    payment = get_payment_intent_for_operator(db, reference)
    payment = expire_payment_if_needed(
        db,
        payment,
        datetime.utcnow()
    )

    if payment.status == PaymentStatus.TICKET_ISSUED:
        return payment

    if payment.status == PaymentStatus.EXPIRED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La orden de pago expiró."
        )

    if payment.status not in [
        PaymentStatus.PAYMENT_DETECTED,
        PaymentStatus.CONFIRMING,
        PaymentStatus.CONFIRMED
    ]:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Primero se debe detectar el pago antes de "
                "registrar confirmaciones."
            )
        )

    if payment.ticket_id:
        payment.status = PaymentStatus.TICKET_ISSUED
        db.commit()
        db.refresh(payment)
        return payment

    payment.confirmations = min(
        payment.confirmations + 1,
        payment.confirmations_required
    )

    if payment.confirmations < payment.confirmations_required:
        payment.status = PaymentStatus.CONFIRMING
        db.commit()
        db.refresh(payment)
        return payment

    payment.status = PaymentStatus.CONFIRMED
    payment.confirmed_at = datetime.utcnow()

    ticket = Ticket(
        event_id=payment.event_id,
        user_id=payment.user_id,
        zone_id=payment.zone_id,
        price_paid=float(payment.amount_pen),
        qr_seed=secrets.token_hex(16)
    )

    db.add(ticket)
    db.flush()

    payment.ticket_id = ticket.id
    payment.status = PaymentStatus.TICKET_ISSUED

    db.commit()
    db.refresh(payment)

    return payment

def list_payment_intents_for_operator(
    db: Session,
    payment_status: PaymentStatus | None = None
) -> list[PaymentIntent]:
    expire_stale_payment_intents(db, datetime.utcnow())
    db.commit()

    query = db.query(PaymentIntent)

    if payment_status is not None:
        query = query.filter(
            PaymentIntent.status == payment_status
        )

    return query.order_by(
        PaymentIntent.created_at.desc()
    ).limit(50).all()