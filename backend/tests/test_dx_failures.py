"""Failure boundaries for the shared launcher use mocked processes and temp files."""

import importlib.util
import subprocess
import urllib.error
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "dev.py"
spec = importlib.util.spec_from_file_location("dx_failures_dev", SCRIPT)
assert spec and spec.loader
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def test_missing_tools_and_interrupted_dependencies(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(launcher.shutil, "which", lambda name: None)
    with pytest.raises(launcher.StartError, match="uv, Node.js and npm"):
        launcher.ensure_dependencies({}, False)

    backend = tmp_path / "backend"
    frontend = tmp_path / "frontend"
    backend.mkdir()
    frontend.mkdir()
    (backend / "uv.lock").touch()
    (frontend / "package-lock.json").touch()
    monkeypatch.setattr(launcher, "BACKEND", backend)
    monkeypatch.setattr(launcher, "FRONTEND", frontend)
    monkeypatch.setattr(launcher.shutil, "which", lambda name: name)
    monkeypatch.setattr(launcher, "node_version", lambda executable, env: (24, 0, 0))
    with pytest.raises(launcher.StartError, match="incomplete"):
        launcher.ensure_dependencies({}, False)


def test_migration_failure_is_classified_without_raw_output(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(launcher.subprocess, "run", lambda *args, **kwargs:
                        subprocess.CompletedProcess(args[0], 1, "", "database is locked token=private-sentinel"))
    with pytest.raises(launcher.StartError, match="locked") as failure:
        launcher.run_checked(["python", "-m", "alembic"], cwd=tmp_path, env={}, label="Alembic migration")
    assert "private-sentinel" not in str(failure.value)


def test_backend_timeout_and_frontend_exit_are_bounded(monkeypatch):
    class Process:
        def __init__(self, result):
            self.result = result

        def poll(self):
            return self.result

    with pytest.raises(launcher.StartError, match="Frontend exited"):
        launcher.wait_http("http://127.0.0.1:1/", Process(1), "Frontend", timeout=1)
    monkeypatch.setattr(launcher.urllib.request, "urlopen", lambda *args, **kwargs:
                        (_ for _ in ()).throw(urllib.error.URLError("synthetic offline")))
    monkeypatch.setattr(launcher.time, "sleep", lambda seconds: None)
    with pytest.raises(launcher.StartError, match="did not become ready"):
        launcher.wait_http("http://127.0.0.1:1/", Process(None), "Backend", timeout=0.01)
