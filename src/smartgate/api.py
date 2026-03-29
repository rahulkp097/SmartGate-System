"""FastAPI backend with PostgreSQL for SmartGate System."""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlmodel import Session, select

from smartgate.gate import GateState, get_controller
from smartgate.logs import add_log, get_logs
from smartgate.database import Vehicle, engine, init_db, get_session
from smartgate.recognition import PlateValidator

app = FastAPI(title="SmartGate Dashboard API")

# Initialize database on startup
@app.on_event("startup")
def on_startup():
    init_db()


class VehicleCreate(BaseModel):
    plate_number: str
    owner_name: Optional[str] = None


class LogEntry(BaseModel):
    plate: str
    authorized: bool


@app.get("/api/status")
async def get_status() -> Dict[str, Any]:
    """Returns the current gate state and recent logs."""
    ctrl = get_controller()
    return {
        "state": ctrl.state.value,
        "recent_logs": get_logs(limit=10)
    }


@app.post("/api/gate/open")
async def open_gate():
    """Opens the gate."""
    get_controller().open()
    return {"message": "Gate opened"}


@app.post("/api/gate/close")
async def close_gate():
    """Closes the gate."""
    get_controller().close()
    return {"message": "Gate closed"}


@app.post("/api/logs")
async def record_log(entry: LogEntry):
    """Adds a new scan entry to the database."""
    return add_log(entry.plate, entry.authorized)


# --- Management API ---

@app.get("/api/vehicles", response_model=List[Vehicle])
async def list_vehicles(session: Session = Depends(get_session)):
    """Retrieves all authorized vehicles."""
    vehicles = session.exec(select(Vehicle)).all()
    return vehicles


@app.post("/api/vehicles", response_model=Vehicle)
async def add_vehicle(vehicle: VehicleCreate, session: Session = Depends(get_session)):
    """Authorizes a new vehicle."""
    validator = PlateValidator()
    cleaned_plate = validator.clean_text(vehicle.plate_number)
    
    if not validator.is_valid_format(cleaned_plate):
        raise HTTPException(status_code=400, detail="Invalid license plate format")

    # Check if already exists
    existing = session.exec(select(Vehicle).where(Vehicle.plate_number == cleaned_plate)).first()
    if existing:
        raise HTTPException(status_code=400, detail="Vehicle already authorized")

    db_vehicle = Vehicle(plate_number=cleaned_plate, owner_name=vehicle.owner_name)
    session.add(db_vehicle)
    session.commit()
    session.refresh(db_vehicle)
    return db_vehicle


@app.delete("/api/vehicles/{plate_number}")
async def remove_vehicle(plate_number: str, session: Session = Depends(get_session)):
    """Deauthorizes a vehicle."""
    validator = PlateValidator()
    cleaned_plate = validator.clean_text(plate_number)
    
    statement = select(Vehicle).where(Vehicle.plate_number == cleaned_plate)
    results = session.exec(statement)
    vehicle = results.one_or_none()
    
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
        
    session.delete(vehicle)
    session.commit()
    return {"message": f"Plate {cleaned_plate} removed from authorized list"}


# Serve standard frontend files
frontend_path = Path(__file__).parent / "frontend"
if frontend_path.is_dir():
    app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")
