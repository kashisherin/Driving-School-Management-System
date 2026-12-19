from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.db.seed import seed_database
from app.db.session import SessionLocal, engine
from app.models import Base

if __name__ == "__main__":
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
        print("Seed finished.")
    finally:
        db.close()
