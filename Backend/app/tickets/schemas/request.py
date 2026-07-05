from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class TicketPurchase(BaseModel):
    event_id: int
    zone_id: int


class TicketValidationRequest(BaseModel):
    ticket_code: str = Field(min_length=1, max_length=64)
    dynamic_token: str = Field(pattern=r"^\d{6}$")


class TicketResponse(BaseModel):
    id: int
    ticket_code: str
    event_id: int
    zone_id: Optional[int] = None
    price_paid: Optional[float] = None
    purchased_at: datetime
    is_used: bool

    class Config:
        from_attributes = True