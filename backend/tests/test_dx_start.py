"""Launcher safety checks use only isolated temporary files and ports."""

import importlib.util
import sqlite3
import subprocess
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
    assert calls == [("native", (5173, 8000, False, False)), ("docker", (8080, None))]


def test_stale_launcher_state_is_removed_without_signalling_pid(tmp_path: Path, monkeypatch):
    state = tmp_path / "state.json"
    state.write_text('{"pid": 99999999, "control_port": 1, "token": "synthetic"}')
    monkeypatch.setattr(launcher, "STATE", state)
    monkeypatch.setattr(launcher, "contact", lambda record, action: None)
    monkeypatch.setattr(launcher, "process_exists", lambda pid: False)
    assert launcher.current_native() is None
    assert not state.exists()


def test_unresponsive_live_state_is_preserved(tmp_path: Path, monkeypatch):
    state = tmp_path / "state.json"
    state.write_text('{"pid": 12345, "control_port": 1, "token": "synthetic"}')
    monkeypatch.setattr(launcher, "STATE", state)
    monkeypatch.setattr(launcher, "contact", lambda record, action: None)
    monkeypatch.setattr(launcher, "process_exists", lambda pid: True)
    with pytest.raises(launcher.StartError, match="control channel"):
        launcher.current_native()
    assert state.exists()


def test_database_revision_and_schema_states(tmp_path: Path, monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    import doctor

    monkeypatch.setattr(doctor, "migration_heads", lambda: {"synthetic_head"})
    path = tmp_path / "native data.sqlite"
    assert launcher.database_state(path) == "fresh"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE alembic_version (version_num TEXT)")
        db.execute("INSERT INTO alembic_version VALUES ('old_head')")
    assert launcher.database_state(path) == "pending"
    with sqlite3.connect(path) as db:
        db.execute("UPDATE alembic_version SET version_num='synthetic_head'")
    assert launcher.database_state(path) == "missing-schema"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE users (id TEXT)")
    assert launcher.database_state(path) == "ready"


def test_migration_failure_categories_are_sanitized():
    assert "locked" in launcher.migration_problem("sqlite3.OperationalError: database is locked")
    assert "unknown" in launcher.migration_problem("Can't locate revision identified by 'old'")
    assert "secret" not in launcher.migration_problem("postgres://user:secret@localhost unreachable")


def test_native_profile_rejects_unavailable_background_and_unconfigured_provider():
    valid = {"APP_ENV": "development", "JWT_SECRET": "x" * 32,
             "AI_PROVIDER": "demo", "EMBEDDING_PROVIDER": "disabled", "INTEL_JOB_MODE": "local"}
    launcher.validate_native_config(valid)
    with pytest.raises(launcher.StartError, match="Celery"):
        launcher.validate_native_config({**valid, "INTEL_JOB_MODE": "celery"})
    with pytest.raises(launcher.StartError, match="OPENAI_API_KEY"):
        launcher.validate_native_config({**valid, "AI_PROVIDER": "openai"})
    with pytest.raises(launcher.StartError, match="EMBEDDING_API_KEY"):
        launcher.validate_native_config({**valid, "EMBEDDING_PROVIDER": "openai"})


def test_node_compatibility_and_install_error_redaction(monkeypatch):
    def version(value: str):
        monkeypatch.setattr(launcher.subprocess, "run", lambda *args, **kwargs:
                            subprocess.CompletedProcess(args[0], 0, value, ""))
        return launcher.node_version("node", {})

    assert version("v24.22.3") == (24, 22, 3)
    assert version("v22.12.0") == (22, 12, 0)
    with pytest.raises(launcher.StartError, match="Node.js 22.12"):
        version("v20.19.0")
    issue = launcher.dependency_problem("npm ci", "EPERM while deleting token=secret")
    assert "locked" in issue
    assert "secret" not in issue
    assert "TLS trust" in launcher.dependency_problem("uv sync", "certificate verify failed")


def test_demo_credentials_are_private_and_reused(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    first = {"APP_ENV": "development", "AI_PROVIDER": "demo"}
    launcher.prepare_demo(first)
    credentials = tmp_path / ".devcollab" / "demo-credentials.json"
    assert credentials.is_file()
    assert len(first["DEVCOLLAB_DEMO_PASSWORD"]) >= 12
    second = {"APP_ENV": "development", "AI_PROVIDER": "demo"}
    launcher.prepare_demo(second)
    assert second["DEVCOLLAB_DEMO_PASSWORD"] == first["DEVCOLLAB_DEMO_PASSWORD"]
    assert second["MAIL_CAPTURE_DIR"] == first["MAIL_CAPTURE_DIR"]
    if sys.platform != "win32":
        assert credentials.stat().st_mode & 0o077 == 0
    with pytest.raises(launcher.StartError, match="development"):
        launcher.prepare_demo({"APP_ENV": "production", "AI_PROVIDER": "demo"})


def test_startup_log_is_rotated(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(launcher, "LOGS", tmp_path)
    log = tmp_path / "startup.log"
    log.write_bytes(b"x" * (2 * 1024 * 1024 + 1))
    launcher.log_event("Synthetic readiness reached")
    assert (tmp_path / "startup.log.1").is_file()
    assert "Synthetic readiness reached" in log.read_text()


def test_worker_readiness_retries_with_a_bound(monkeypatch):
    attempts = []

    def check(*args, **kwargs):
        attempts.append(args)
        if len(attempts) < 3:
            raise launcher.StartError("synthetic worker delay")

    monkeypatch.setattr(launcher, "run_checked", check)
    monkeypatch.setattr(launcher.time, "sleep", lambda seconds: None)
    launcher.wait_worker(["docker", "compose"], {})
    assert len(attempts) == 3
