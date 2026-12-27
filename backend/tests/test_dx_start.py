"""Launcher safety checks use only isolated temporary files and ports."""

import importlib.util
import sqlite3
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "dev.py"
spec = importlib.util.spec_from_file_location("dx_dev", SCRIPT)
assert spec and spec.loader
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def test_profile_precedence_and_invalid_entry(tmp_path: Path):
    profile = tmp_path / ".env.native"
    profile.write_text("# synthetic\nJWT_SECRET=private-value\nAI_PROVIDER=demo\n")
    loaded = launcher.profile_environment(profile, {"JWT_SECRET": "shell-value"})
    assert loaded["JWT_SECRET"] == "shell-value"
    assert loaded["AI_PROVIDER"] == "demo"
    profile.write_text("INVALID LINE\n")
    with pytest.raises(launcher.StartError, match="line 1"):
        launcher.profile_environment(profile, {})


def test_sqlite_backup_preserves_wal_snapshot(tmp_path: Path):
    database = tmp_path / "database with spaces.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE sample (value TEXT)")
        db.execute("INSERT INTO sample VALUES ('synthetic')")
        db.commit()
    backup = launcher.backup_database(database)
    assert backup and backup.is_file()
    with sqlite3.connect(backup) as db:
        assert db.execute("SELECT value FROM sample").fetchone() == ("synthetic",)
    with sqlite3.connect(database) as db:
        assert db.execute("SELECT value FROM sample").fetchone() == ("synthetic",)


def test_invalid_port_fails():
    with pytest.raises(launcher.StartError, match="Ports must"):
        launcher.check_port(0)


def test_mode_specific_default_ports(monkeypatch):
    calls = []
    monkeypatch.setattr(launcher, "native_start", lambda *args: calls.append(("native", args)))
    monkeypatch.setattr(launcher, "docker_start", lambda *args: calls.append(("docker", args)))
    monkeypatch.setattr(sys, "argv", ["dev.py"])
    assert launcher.main() == 0
    monkeypatch.setattr(sys, "argv", ["dev.py", "--mode", "docker"])
    assert launcher.main() == 0
    assert calls == [("native", (5173, 8000, False)), ("docker", (8080, None))]
