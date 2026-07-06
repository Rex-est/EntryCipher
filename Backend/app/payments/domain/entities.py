from datetime import datetime
from enum import Enum
from uuid import uuid4

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum as SqlEnum,
    ForeignKey,
    Integer,
    Numeric,
    String,
)

from shared.database.connection import Base


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PAYMENT_DETECTED = "PAYMENT_DETECTED"
    CONFIRMING = "CONFIRMING"
    CONFIRMED = "CONFIRMED"
    TICKET_ISSUED = "TICKET_ISSUED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"


def generate_payment_reference() -> str:
    return f"ECP-{uuid4().hex[:12].upper()}"


class PaymentIntent(Base):
    __tablename__ = "payment_intents"

    id = Column(Integer, primary_key=True, index=True)

    reference = Column(
        String(32),
        unique=True,
        index=True,
        nullable=False,
        default=generate_payment_reference
    )

    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    zone_id = Column(Integer, ForeignKey("event_zones.id"), nullable=False)
    pricing_tier_id = Column(
        Integer,
        ForeignKey("pricing_tiers.id"),
        nullable=False
    )
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    amount_pen = Column(Numeric(12, 2), nullable=False)
    amount_usdt = Column(Numeric(18, 6), nullable=False)
    exchange_rate = Column(Numeric(12, 4), nullable=False)

    currency = Column(String(8), nullable=False, default="USDT")
    network = Column(
        String(64),
        nullable=False,
        default="Polygon Amoy Sandbox"
    )
    payment_address = Column(String(128), nullable=False)

    is_demo = Column(Boolean, nullable=False, default=True)

    status = Column(
        SqlEnum(
            PaymentStatus,
            name="payment_status",
            native_enum=False,
            length=32
        ),
        nullable=False,
        default=PaymentStatus.PENDING
    )

    confirmations = Column(Integer, nullable=False, default=0)
    confirmations_required = Column(Integer, nullable=False, default=3)

    transaction_hash = Column(
        String(128),
        unique=True,
        nullable=True
    )

    expires_at = Column(DateTime, nullable=False)
    detected_at = Column(DateTime, nullable=True)
    confirmed_at = Column(DateTime, nullable=True)

    ticket_id = Column(
        Integer,
        ForeignKey("tickets.id"),
        unique=True,
        nullable=True
    )

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow
    )