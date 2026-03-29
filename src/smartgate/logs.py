"""Logging system for storing license plate scan history in PostgreSQL."""

from typing import Any, Dict, List, Optional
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
                "datetime": log.timestamp.strftime("%Y-%m-%d %I:%M:%S %p"),
                "authorized": log.authorized,
                "direction": log.direction
            }
            for log in results
        ]


def add_log(plate: str, authorized: bool, direction: str = "IN") -> Optional[Dict[str, Any]]:
    """Adds a new scan entry to the database, with a 120s buffer for duplicates."""
    with Session(engine) as session:
        # Check for duplicate in last 120 seconds
        stmt = select(ScanLog).where(
            ScanLog.plate_number == plate,
            ScanLog.direction == direction
        ).order_by(desc(ScanLog.timestamp)).limit(1)
        last_log = session.exec(stmt).first()
        
        if last_log:
            diff = (datetime.now() - last_log.timestamp).total_seconds()
            if diff < 120:  # 2 minute buffer
                return None  # Signal duplicate

        new_log = ScanLog(plate_number=plate, authorized=authorized, direction=direction)
        session.add(new_log)
        session.commit()
        session.refresh(new_log)
        
        return {
            "id": new_log.id,
            "plate": new_log.plate_number,
            "datetime": new_log.timestamp.strftime("%Y-%m-%d %I:%M:%S %p"),
            "authorized": new_log.authorized,
            "direction": new_log.direction
        }
