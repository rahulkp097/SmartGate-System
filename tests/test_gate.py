import json
from importlib import reload

import pytest


@pytest.fixture
def isolated_state(monkeypatch, tmp_path):
    path = tmp_path / "state.json"
    monkeypatch.setenv("SMARTGATE_STATE_FILE", str(path))
    yield path
    monkeypatch.delenv("SMARTGATE_STATE_FILE", raising=False)


def test_starts_closed(isolated_state):
    import smartgate.gate as gate

    reload(gate)
    c = gate.GateController()
    assert c.state == gate.GateState.CLOSED


def test_open_persists(isolated_state):
    import smartgate.gate as gate

    reload(gate)
    gate.GateController().open()
    reload(gate)
    assert gate.GateController().state == gate.GateState.OPEN
    data = json.loads(isolated_state.read_text(encoding="utf-8"))
    assert data["state"] == "open"


def test_close_after_open(isolated_state):
    import smartgate.gate as gate

    reload(gate)
    gate.GateController().open()
    gate.GateController().close()
    reload(gate)
    assert gate.GateController().state == gate.GateState.CLOSED


def test_corrupt_state_file_defaults_closed(isolated_state):
    isolated_state.write_text("not json", encoding="utf-8")
    import smartgate.gate as gate

    reload(gate)
    assert gate.GateController().state == gate.GateState.CLOSED
