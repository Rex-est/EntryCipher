from datetime import datetime, timedelta
from decimal import Decimal

from app.payments.domain.entities import PaymentIntent, PaymentStatus


def test_payment_intent_defaults_to_pending_sandbox_payment(db):
    payment = PaymentIntent(
        event_id=1,
        zone_id=1,
        pricing_tier_id=1,
        user_id=1,
        amount_pen=Decimal("85.00"),
        amount_usdt=Decimal("22.666667"),
        exchange_rate=Decimal("3.7500"),
        payment_address="sandbox://entrycipher/ECP-DEMO-001",
        expires_at=datetime.utcnow() + timedelta(minutes=10)
    )

    db.add(payment)
    db.commit()
    db.refresh(payment)

    assert payment.reference.startswith("ECP-")
    assert payment.status == PaymentStatus.PENDING
    assert payment.confirmations == 0
    assert payment.confirmations_required == 3
    assert payment.currency == "USDT"
    assert payment.network == "Polygon Amoy Sandbox"
    assert payment.is_demo is True
    assert payment.ticket_id is None
    assert payment.amount_pen == Decimal("85.00")