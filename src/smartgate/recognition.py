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
        """Check if the text follows Standard Indian or BH license plate formats.
        - Standard: RJ14CV0002 or VVIP (RJ14CV1)
        - BH Series: 22BH6517A
        """
        # Standard Format: [State][Dist][Series][Number 1-4 digits]
        std_pattern = r'^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{1,4}$'
        # BH Format: [Year]BH[Number 4 digits][Series 1-2 letters]
        bh_pattern = r'^[0-9]{2}BH[0-9]{4}[A-Z]{1,2}$'
        
        return bool(re.match(std_pattern, text)) or bool(re.match(bh_pattern, text))

    def fix_common_ocr_errors(self, text: str) -> str:
        """Corrects common OCR mistakes like O instead of 0 based on position."""
        if len(text) < 4: return text
        chars = list(text)
        
        # BH specific cleanup (YYBH...)
        if len(text) >= 4 and text[2:4] == "BH":
            for i in [0, 1]: # Year digits
                if chars[i] == 'O': chars[i] = '0'
            for i in range(4, 8): # 4-digit number
                if i < len(chars) and chars[i] == 'O': chars[i] = '0'
            return "".join(chars)

        # Standard plate cleanup
        # Fix District (Pos 2-3) if they look like letters
        if len(chars) > 3:
            for i in [2, 3]:
                if chars[i] == 'O': chars[i] = '0'
                if chars[i] == 'I': chars[i] = '1'

        # Fix Final Numbers (Last digits)
        # Scan from the back until we hit a letter
        for i in range(len(chars) - 1, -1, -1):
            if chars[i].isdigit() or chars[i] in ['O', 'I', 'Z']:
                if chars[i] == 'O': chars[i] = '0'
                if chars[i] == 'I': chars[i] = '1'
                if chars[i] == 'Z': chars[i] = '2'
            else:
                break # Hit the series letter(s)
            
        return "".join(chars)

    def is_authorized(self, text: str) -> bool:
        """Returns True if the plate is in the database's authorized list."""
        cleaned = self.clean_text(text)
        corrected = self.fix_common_ocr_errors(cleaned)
        
        with Session(engine) as session:
            statement = select(Vehicle).where(Vehicle.plate_number == corrected)
            result = session.exec(statement).first()
            return result is not None
