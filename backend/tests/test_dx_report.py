"""Shareable report must not contain private process settings."""

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "report.py"


def test_report_omits_secret_environment_values(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPT.parent))
    spec = importlib.util.spec_from_file_location("dx_report", SCRIPT)
    assert spec and spec.loader
    report = importlib.util.module_from_spec(spec)
    sys.modules["dx_report"] = report
    spec.loader.exec_module(report)
    monkeypatch.setenv("JWT_SECRET", "private-sentinel-value")
    monkeypatch.setattr(report, "inspect", lambda mode, backend, frontend: [{"status": "PASS", "name": "Synthetic"}])
    monkeypatch.setattr(report, "commit_sha", lambda: "a" * 40)
    result = report.create_report("native")
    assert result["commit"] == "a" * 40
    assert "private-sentinel-value" not in str(result)
