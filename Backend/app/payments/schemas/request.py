from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class PaymentIntentCreate(BaseModel):
    event_id: int
    zone_id: int


class PaymentIntentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    reference: str
    event_id: int
    zone_id: int
    pricing_tier_id: int

    amount_pen: Decimal
    amount_usdt: Decimal
    exchange_rate: Decimal

    currency: str
    network: str
    payment_address: str
    is_demo: bool

    status: str
    confirmations: int
    confirmations_required: int

    transaction_hash: str | None = None
    ticket_id: int | None = None

    expires_at: datetime
    detected_at: datetime | None = None
    confirmed_at: datetime | None = None
    created_at: datetime