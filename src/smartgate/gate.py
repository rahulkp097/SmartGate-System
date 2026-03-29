"""Local gate state: persisted under the user home directory (demo / simulation)."""

from __future__ import annotations

import json
import os
from enum import Enum
from pathlib import Path


class GateState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"


def _state_file() -> Path:
    override = os.environ.get("SMARTGATE_STATE_FILE")
    if override:
        return Path(override).expanduser()
    return Path.home() / ".smartgate" / "state.json"


def _load_state() -> GateState:
    path = _state_file()
    if not path.is_file():
        return GateState.CLOSED
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        raw = data.get("state", GateState.CLOSED.value)
        return GateState.OPEN if raw == GateState.OPEN.value else GateState.CLOSED
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return GateState.CLOSED


def _save_state(state: GateState) -> None:
    path = _state_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"state": state.value}), encoding="utf-8")


class GateController:
    """Tracks gate position; state survives separate CLI runs."""

    def __init__(self) -> None:
        self._state = _load_state()

    @property
    def state(self) -> GateState:
        return self._state

    def open(self) -> None:
        self._state = GateState.OPEN
        _save_state(self._state)

    def close(self) -> None:
        self._state = GateState.CLOSED
        _save_state(self._state)


def get_controller() -> GateController:
    return GateController()
