import pytest
from smartgate.recognition import PlateValidator

def test_plate_validator_cleaning():
    validator = PlateValidator()
    assert validator.clean_text(" ABC-123 ") == "ABC-123"
    assert validator.clean_text("abc-123!") == "ABC-123"
    assert validator.clean_text("  gh-99  ") == "GH-99"

def test_plate_validator_authorization():
    # Using defaults: ABC-123, GATE-99, SMART-01
    validator = PlateValidator()
    assert validator.is_authorized("abc-123") is True
    assert validator.is_authorized("gate-99") is True
    assert validator.is_authorized("unknown") is False

def test_plate_validator_custom_auth():
    validator = PlateValidator(authorized_plates={"DEMO-01"})
    assert validator.is_authorized("demo-01") is True
    assert validator.is_authorized("ABC-123") is False

def test_plate_format():
    validator = PlateValidator()
    assert validator.is_valid_format("ABC-123") is True
    assert validator.is_valid_format("A") is False # Too short
    assert validator.is_valid_format("VERY-LONG-PLATE-NAME") is False # Too long
