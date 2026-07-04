from sqlalchemy.orm import Session
from shared.database.connection import SessionLocal
from app.auth.domain.entities import AuthorizedPerson

def list_people():
    db = SessionLocal()
    try:
        people = db.query(AuthorizedPerson).limit(10).all()
        print(f"{'DNI':<12} | {'Full Name'}")
        print("-" * 30)
        for p in people:
            print(f"{p.dni:<12} | {p.full_name}")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    list_people()
