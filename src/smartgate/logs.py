"""Logging system for storing license plate scan history in PostgreSQL."""

from typing import Any, Dict, List
from datetime import datetime

from sqlmodel import Session, select, desc

from smartgate.database import ScanLog, engine


def get_logs(limit: int = 10) -> List[Dict[str, Any]]:
    """Retrieves the last N scan entries from the database."""
    with Session(engine) as session:
        statement = select(ScanLog).order_by(desc(ScanLog.timestamp)).limit(limit)
        results = session.exec(statement).all()
        
        return [
            {
                "id": log.id,
                "plate": log.plate_number,
                "datetime": log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
                "authorized": log.authorized
            }
            for log in results
        ]


def add_log(plate: str, authorized: bool) -> Dict[str, Any]:
    """Adds a new scan entry to the database."""
    with Session(engine) as session:
        new_log = ScanLog(plate_number=plate, authorized=authorized)
        session.add(new_log)
        session.commit()
        session.refresh(new_log)
        
        return {
            "id": new_log.id,
            "plate": new_log.plate_number,
            "datetime": new_log.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "authorized": new_log.authorized
        }
