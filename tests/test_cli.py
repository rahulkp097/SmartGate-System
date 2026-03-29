import sys
from importlib import reload

import pytest


def test_main_default_status(capsys, monkeypatch, tmp_path):
    monkeypatch.setenv("SMARTGATE_STATE_FILE", str(tmp_path / "cli.json"))
    import smartgate.cli as cli
    import smartgate.gate as gate

    reload(gate)
    reload(cli)
    monkeypatch.setattr(sys, "argv", ["smartgate"])
    cli.main()
    assert "Gate is" in capsys.readouterr().out


def test_version_exits_zero(monkeypatch):
    import smartgate.cli as cli

    reload(cli)
    monkeypatch.setattr(sys, "argv", ["smartgate", "--version"])
    with pytest.raises(SystemExit) as exc:
        cli.main()
    assert exc.value.code == 0
