"""License plate recognition validation and authorization using PostgreSQL."""

import re
from typing import Optional

from sqlmodel import Session, select

from smartgate.database import Vehicle, engine


class PlateValidator:
    """Validates and checks authorization for license plates from the database."""

    def clean_text(self, text: str) -> str:
        """Removes noise and standardizes the plate text."""
        # Remove non-alphanumeric characters and uppercase
        return re.sub(r'[^A-Z0-9-]', '', text.upper()).strip('-')

    def is_valid_format(self, text: str) -> bool:
        """Check if the text follows a basic license plate format (alphanumeric)."""
        # Minimum 3 chars, max 10, alphanumeric and dashes
        if not (3 <= len(text) <= 12):  # Slightly extended for some plates
            return False
        return bool(re.match(r'^[A-Z0-9-]+$', text))

    def is_authorized(self, text: str) -> bool:
        """Returns True if the plate is in the database's authorized list."""
        cleaned = self.clean_text(text)
        with Session(engine) as session:
            statement = select(Vehicle).where(Vehicle.plate_number == cleaned)
            result = session.exec(statement).first()
            return result is not None
