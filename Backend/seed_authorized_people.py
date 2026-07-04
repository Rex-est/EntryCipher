from sqlalchemy.orm import Session
from shared.database.connection import SessionLocal, engine
from app.auth.domain.entities import AuthorizedPerson
import random

def seed_data():
    db = SessionLocal()
    try:
        first_names = ["Juan", "Maria", "Jose", "Ana", "Luis", "Carmen", "Pedro", "Laura", "Carlos", "Elena", "Diego", "Sofia", " Javier", "Lucia", "Manuel", "Isabel", "Ricardo", "Claudia", "Fernando", "Marta"]
        last_names = ["Garcia", "Rodriguez", "Lopez", "Martinez", "Gonzalez", "Perez", "Sanchez", "Ramirez", "Torres", "Flores", "Rivera", "Gomez", "Diaz", "Cruz", "Morales", "Ortiz", "Gutierrez", "Reyes", "Ruiz", "Alvarez"]
        
        print("Seeding authorized people...")
        
        for i in range(100):
            dni = str(random.randint(10000000, 99999999))
            # Avoid duplicates
            while db.query(AuthorizedPerson).filter(AuthorizedPerson.dni == dni).first():
                dni = str(random.randint(10000000, 99999999))
            
            full_name = f"{random.choice(first_names)} {random.choice(last_names)}"
            
            person = AuthorizedPerson(dni=dni, full_name=full_name)
            db.add(person)
        
        db.commit()
        print("Successfully added 100 authorized people!")
    except Exception as e:
        print(f"Error seeding data: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    seed_data()
