"""Webcam and OCR logic for license plate recognition."""

import os
import time
from typing import Optional, Tuple, Callable

import cv2
import numpy as np
import pytesseract

from smartgate.recognition import PlateValidator


class Scanner:
    """Handles the webcam feed and license plate recognition."""

    def __init__(self, debug: bool = False) -> None:
        self.debug = debug
        self._validator = PlateValidator()
        self._cap = None

    def _preprocess_image(self, frame: np.ndarray) -> np.ndarray:
        """Standardize image for OCR."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        # Apply bilateral filter to remove noise while keeping edges sharp
        gray = cv2.bilateralFilter(gray, 11, 17, 17)
        return gray

    def _find_plate_contours(self, gray: np.ndarray):
        """Find rectangular contours that look like license plates."""
        edged = cv2.Canny(gray, 30, 200)
        contours, _ = cv2.findContours(edged.copy(), cv2.RETR_TREE, cv2.CHAIN_APPROX_SIMPLE)
        contours = sorted(contours, key=cv2.contourArea, reverse=True)[:10]

        plate_contour = None
        for c in contours:
            peri = cv2.arcLength(c, True)
            approx = cv2.approxPolyDP(c, 0.02 * peri, True)
            if len(approx) == 4:  # Looking for a quadrilateral
                plate_contour = approx
                break
        return plate_contour

    def scan_once(self) -> Optional[str]:
        """Capture one frame and try to read a plate."""
        if self._cap is None:
            self._cap = cv2.VideoCapture(0)

        ret, frame = self._cap.read()
        if not ret:
            return None

        gray = self._preprocess_image(frame)
        plate_contour = self._find_plate_contours(gray)

        if plate_contour is not None:
            # Crop to the plate area
            x, y, w, h = cv2.boundingRect(plate_contour)
            roi = gray[y:y+h, x:x+w]

            # Perform OCR
            config = '--psm 7'  # PSM 7: Treat the image as a single text line.
            text = pytesseract.image_to_string(roi, config=config)
            cleaned = self._validator.clean_text(text)

            if self.debug:
                print(f"Candidate: {cleaned}")

            if self._validator.is_valid_format(cleaned):
                return cleaned

        return None

    def run_loop(
        self, 
        timeout_sec: int = 30, 
        on_plate: Optional[Callable[[str], None]] = None
    ) -> Optional[str]:
        """Runs the scanner loop until a valid plate is found or timeout.
        If on_plate is provided, it runs in continuous mode.
        """
        print("Opening camera... (Press 'q' in the window to quit)")
        self._cap = cv2.VideoCapture(0)
        
        start_time = time.time()
        last_detection_time = 0
        last_plate = ""
        found_plate = None
        cooldown = 5  # seconds

        try:
            while True:
                # Check timeout ONLY if non-continuous
                if on_plate is None and (time.time() - start_time > timeout_sec):
                    break
                    
                ret, frame = self._cap.read()
                if not ret:
                    break

                # Draw status indicators
                mode_str = "Continuous Mode" if on_plate else "Single Scan Mode"
                cv2.putText(frame, f"SmartGate: {mode_str}", (20, 40),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                
                # Show the feed
                cv2.imshow("SmartGate Scanner", frame)

                # Try to find a plate in the current frame
                plate = self.scan_once()
                if plate:
                    curr_time = time.time()
                    # Cooldown logic for continuous mode
                    if on_plate:
                        if plate != last_plate or (curr_time - last_detection_time > cooldown):
                            print(f"Detected: {plate}")
                            on_plate(plate)
                            last_plate = plate
                            last_detection_time = curr_time
                    else:
                        found_plate = plate
                        break

                # Handle quit
                if cv2.waitKey(1) & 0xFF == ord('q'):
                    break
        finally:
            self.close()

        return found_plate

    def close(self) -> None:
        if self._cap:
            self._cap.release()
        cv2.destroyAllWindows()
        self._cap = None
