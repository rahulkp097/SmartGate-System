import os
from datetime import datetime
from typing import Optional, List

from sqlmodel import Field, SQLModel, create_engine, Session, select


# Default connection string (Postgres on Mac often uses the username as the DB)
# Replace 'dieturetec' with the actual system user if different.
DEFAULT_DB_URL = "postgresql://dieturetec@localhost/smartgate"
DATABASE_URL = os.getenv("DATABASE_URL", DEFAULT_DB_URL)


class Vehicle(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    plate_number: str = Field(index=True, unique=True)
    owner_name: Optional[str] = None
    date_added: datetime = Field(default_factory=datetime.now)
    is_inside: bool = Field(default=False)


class ScanLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    plate_number: str
    timestamp: datetime = Field(default_factory=datetime.now)
    authorized: bool
    direction: str = Field(default="IN")


engine = create_engine(DATABASE_URL)


def init_db():
    SQLModel.metadata.create_all(engine)


def get_session():
    with Session(engine) as session:
        yield session
