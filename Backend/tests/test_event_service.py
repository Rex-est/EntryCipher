import pytest
from app.events.infrastructure import repository as event_repo
from app.events.schemas.request import EventCreate

def test_create_event_basic(db):
    event_data = EventCreate(
        name="New Event",
        location="Venue",
        date="2026-01-01"
    )
    event = event_repo.create_event(db, event_data)
    assert event.id is not None
    assert event.name == "New Event"
