import secrets
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from app.tickets.domain.entities import Ticket
from app.events.domain.entities import Event, EventZone, PricingTier
from datetime import datetime
import pyotp

def buy_ticket(db: Session, event_id: int, user_id: int, zone_id: int):
    # 1. Verificar si el evento existe
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="El evento solicitado no existe.")

    # 2. Verificar si la zona existe y pertenece al evento
    zone = db.query(EventZone).filter(EventZone.id == zone_id, EventZone.event_id == event_id).first()
    if not zone:
        raise HTTPException(status_code=404, detail="La zona seleccionada no existe para este evento.")

    # 2.5 Verificar límite de compra por usuario
    user_tickets_count = db.query(Ticket).filter(
        Ticket.event_id == event_id, 
        Ticket.user_id == user_id
    ).count()
    
    if user_tickets_count >= (event.max_tickets_per_user or 4):
        raise HTTPException(
            status_code=400, 
            detail=f"Has alcanzado el límite máximo de {event.max_tickets_per_user} entradas para este evento."
        )

    # 3. Verificar fechas de venta
    now = datetime.utcnow()
    if event.start_presale_date and now < event.start_presale_date:
        raise HTTPException(status_code=400, detail="La venta aún no ha comenzado.")
    if event.end_publish_date and now > event.end_publish_date:
        raise HTTPException(status_code=400, detail="La venta para este evento ha finalizado.")

    # 4. Encontrar el Tier (Fase de precio) activo
    # Criterio: El primer tier activo que tenga stock
    active_tier = None
    tiers = db.query(PricingTier).filter(
        PricingTier.zone_id == zone_id,
        PricingTier.is_active == True
    ).order_by(PricingTier.price.asc()).all()

    for tier in tiers:
        # Contar cuántos tickets se han vendido en este tier
        # (Para una implementación más robusta, el Ticket debería tener un tier_id)
        # Por ahora, comparamos contra el stock_limit de la zona o del tier
        sold_in_tier = db.query(Ticket).filter(
            Ticket.zone_id == zone_id,
            Ticket.price_paid == tier.price # Un proxy para el tier
        ).count()
        
        if sold_in_tier < tier.stock_limit:
            active_tier = tier
            break
    
    if not active_tier:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="¡Sold Out! No hay fases de precio disponibles con stock para esta zona."
        )

    # 5. Generar semilla aleatoria para el QR
    seed = secrets.token_hex(16)

    new_ticket = Ticket(
        event_id=event_id,
        user_id=user_id,
        zone_id=zone_id,
        price_paid=active_tier.price,
        qr_seed=seed
    )
    
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)
    return new_ticket

def get_my_tickets(db: Session, user_id: int):
    return db.query(Ticket).filter(Ticket.user_id == user_id).all()

def get_dynamic_qr_token(db: Session, ticket_code: str, user_id: int):
    ticket = db.query(Ticket).filter(
        Ticket.ticket_code == ticket_code, 
        Ticket.user_id == user_id
    ).first()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket no encontrado")

    import base64
    b32_seed = base64.b32encode(ticket.qr_seed.encode()).decode()
    totp = pyotp.TOTP(b32_seed, interval=60)
    
    return {
        "dynamic_token": totp.now(),
        "expires_in": totp.interval - (datetime.now().timestamp() % totp.interval)
    }
    
def validate_ticket(db: Session, combined_code: str):
    combined_code = combined_code.strip()
    # 1. Determinar si es validación por QR (combinado) o manual (solo código)
    is_qr_validation = "|" in combined_code
    
    if is_qr_validation:
        ticket_code, dynamic_token = combined_code.split("|", 1)
        ticket_code = ticket_code.strip()
        dynamic_token = dynamic_token.strip()
    else:
        ticket_code = combined_code
        dynamic_token = None
    
    ticket = db.query(Ticket).filter(Ticket.ticket_code == ticket_code).first()
    
    if not ticket:
        raise HTTPException(status_code=404, detail="¡ALERTA! Ticket no encontrado.")
    
    if ticket.is_used:
        raise HTTPException(status_code=400, detail="¡ACCESO DENEGADO! Ya usado.")

    # 2. Si es validación por QR, verificar el token dinámico (TOTP)
    if is_qr_validation:
        import base64
        b32_seed = base64.b32encode(ticket.qr_seed.encode()).decode()
        totp = pyotp.TOTP(b32_seed, interval=60)
        
        if not totp.verify(dynamic_token):
            raise HTTPException(status_code=400, detail="CÓDIGO EXPIRADO O INVÁLIDO.")

    # 3. Obtener datos del usuario y del ticket
    from app.auth.domain.entities import User
    from app.events.domain.entities import Event, EventZone
    
    user = db.query(User).filter(User.id == ticket.user_id).first()
    event = db.query(Event).filter(Event.id == ticket.event_id).first()
    zone = db.query(EventZone).filter(EventZone.id == ticket.zone_id).first()

    ticket.is_used = True
    db.commit()
    db.refresh(ticket)
    
    return {
        "status": "SUCCESS",
        "message": "ACCESO AUTORIZADO",
        "user": {
            "dni": user.dni,
            "email": user.email,
            "full_name": user.full_name
        },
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
    
    # Limpiamos la tabla primero para evitar duplicados y tener una lista fresca
    db.query(AuthorizedPerson).delete()
    
    first_names = ["Juan", "Maria", "Jose", "Ana", "Luis", "Carmen", "Pedro", "Laura", "Carlos", "Elena", "Diego", "Sofia", " Javier", "Lucia", "Manuel", "Isabel", "Ricardo", "Claudia", "Fernando", "Marta"]
    last_names = ["Garcia", "Rodriguez", "Lopez", "Martinez", "Gonzalez", "Perez", "Sanchez", "Ramirez", "Torres", "Flores", "Rivera", "Gomez", "Diaz", "Cruz", "Morales", "Ortiz", "Gutierrez", "Reyes", "Ruiz", "Alvarez"]
    
    count = 0
    for i in range(100):
        dni = str(random.randint(10000000, 99999999))
        while db.query(AuthorizedPerson).filter(AuthorizedPerson.dni == dni).first():
            dni = str(random.randint(10000000, 99999999))
        
        full_name = f"{random.choice(first_names)} {random.choice(last_names)}"
        person = AuthorizedPerson(dni=dni, full_name=full_name)
        db.add(person)
        count += 1
    
    db.commit()
    return {"message": f"Successfully added {count} authorized people!"}

def list_authorized_people(db: Session):
    from app.auth.domain.entities import AuthorizedPerson
    return db.query(AuthorizedPerson).limit(10).all()

