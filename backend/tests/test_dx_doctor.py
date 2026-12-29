"""The environment doctor reports problems without changing developer data."""

import importlib.util
import json
import socket
import sqlite3
from pathlib import Path

from alembic.script import ScriptDirectory


def load_doctor():
    path = Path(__file__).resolve().parents[2] / "scripts" / "doctor.py"
    spec = importlib.util.spec_from_file_location("devcollab_doctor", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_sqlite_preflight_is_read_only_and_checks_revision(tmp_path, monkeypatch):
    doctor = load_doctor()
    monkeypatch.setattr(doctor, "BACKEND", tmp_path)
    database = tmp_path / "with spaces.sqlite"
    with sqlite3.connect(database) as db:
        db.execute("CREATE TABLE alembic_version (version_num TEXT NOT NULL)")
        db.execute("INSERT INTO alembic_version VALUES ('220_webhook_processing')")
        db.execute("CREATE TABLE users (id TEXT PRIMARY KEY)")
    before = database.read_bytes()
    assert doctor.sqlite_status("sqlite:///./with spaces.sqlite", {"220_webhook_processing"})["status"] == "PASS"
    assert database.read_bytes() == before
    assert doctor.sqlite_status("sqlite:///./with spaces.sqlite", {"future"})["status"] == "FAIL"
    missing = tmp_path / "missing.sqlite"
    assert doctor.sqlite_status("sqlite:///./missing.sqlite", {"future"})["status"] == "WARNING"
    assert not missing.exists()


def test_port_conflict_and_invalid_port_are_reported():
    doctor = load_doctor()
    with socket.socket() as held:
        held.bind(("127.0.0.1", 0))
        port = held.getsockname()[1]
        assert doctor.port_status("API", port)["status"] == "WARNING"
    assert doctor.port_status("API", port)["status"] == "PASS"
    assert doctor.port_status("API", 0)["status"] == "FAIL"


def test_missing_required_and_optional_tools_are_distinct(monkeypatch):
    doctor = load_doctor()
    monkeypatch.setattr(doctor.shutil, "which", lambda executable: None)
    assert doctor.tool("uv", ("uv",))["status"] == "FAIL"
    assert doctor.tool("Docker CLI", ("docker",), required=False)["status"] == "OPTIONAL"


def test_json_does_not_disclose_environment_secrets(tmp_path, monkeypatch, capsys):
    doctor = load_doctor()
    backend = tmp_path / "backend"
    frontend = tmp_path / "frontend"
    (backend / "migrations" / "versions").mkdir(parents=True)
    frontend.mkdir()
    monkeypatch.setattr(doctor, "ROOT", tmp_path)
    monkeypatch.setattr(doctor, "BACKEND", backend)
    monkeypatch.setattr(doctor, "FRONTEND", frontend)
    monkeypatch.setattr(doctor, "tool", lambda name, candidates, required=True: doctor.finding(name, "OPTIONAL", "Unavailable."))
    secret = "synthetic-secret-never-display"
    monkeypatch.setenv("JWT_SECRET", secret)
    monkeypatch.setenv("OPENAI_API_KEY", secret)
    monkeypatch.setenv("AI_PROVIDER", "openai")
    assert doctor.main(["--mode", "native", "--json"]) == 2
    output = capsys.readouterr().out
    report = json.loads(output)
    assert report["mode"] == "native" and report["ok"] is False
    assert secret not in output
    assert any(item["name"] == "Backend dependencies" and item["status"] == "FAIL" for item in report["findings"])


def test_migration_head_reader_matches_checked_out_source():
    doctor = load_doctor()
    expected = set(ScriptDirectory(str(doctor.BACKEND / "migrations")).get_heads())
    assert expected == doctor.migration_heads() == {"230_mail_outbox"}


def test_runtime_and_disk_boundaries_are_actionable():
    doctor = load_doctor()
    assert doctor.python_status((3, 11), "3.11")["status"] == "FAIL"
    assert doctor.python_status((3, 12), "3.12")["status"] == "PASS"
    assert doctor.disk_status(500 * 1024**2)["status"] == "FAIL"
    assert doctor.disk_status(2 * 1024**3)["status"] == "WARNING"
    assert doctor.disk_status(4 * 1024**3)["status"] == "PASS"
