"""FastAPI backend with PostgreSQL for SmartGate System."""

import os
import subprocess
import signal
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
    direction: str = "IN"


class ScannerManager:
    """Manages the background scanning process."""
    def __init__(self):
        self.process: Optional[subprocess.Popen] = None
        self.current_direction: Optional[str] = None

    def start(self, direction: str):
        if self.process and self.process.poll() is None:
            raise HTTPException(status_code=400, detail=f"Scanner already running ({self.current_direction})")
        
        # Launch the scan CLI as a subprocess to handle GUI window on Mac correctly
        cmd = ["python", "-m", "smartgate", "scan", "-c", "--direction", direction]
        self.process = subprocess.Popen(cmd)
        self.current_direction = direction

    def stop(self):
        if self.process:
            self.process.terminate()
            self.process.wait(timeout=5)
            self.process = None
            self.current_direction = None

    def get_status(self):
        is_running = self.process is not None and self.process.poll() is None
        return {
            "is_running": is_running,
            "direction": self.current_direction if is_running else None
        }

scanner_manager = ScannerManager()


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
async def record_log(entry: LogEntry, session: Session = Depends(get_session)):
    """Adds a new scan entry and toggles the vehicle's inside status."""
    result = add_log(entry.plate, entry.authorized, entry.direction)
    
    if result and entry.authorized:
        # Trigger gate opening
        get_controller().open()
        
        # Toggle 'is_inside' flag in the vehicle table
        statement = select(Vehicle).where(Vehicle.plate_number == entry.plate)
        vehicle = session.exec(statement).first()
        if vehicle:
            vehicle.is_inside = (entry.direction == "IN")
            session.add(vehicle)
            session.commit()
            
    return result or {"status": "duplicate_ignored"}


# --- Scanner Control API ---

@app.get("/api/scanner/status")
async def get_scanner_status():
    """Returns the current camera status."""
    return scanner_manager.get_status()


@app.post("/api/scanner/start")
async def start_scanner(direction: str):
    """Starts the scanner for a specific direction."""
    if direction not in ["IN", "OUT"]:
        raise HTTPException(status_code=400, detail="Direction must be IN or OUT")
    
    scanner_manager.start(direction)
    return {"message": f"{direction} scanner started"}


@app.post("/api/scanner/stop")
async def stop_scanner():
    """Stops any running scanner."""
    scanner_manager.stop()
    return {"message": "Scanner stopped"}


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
