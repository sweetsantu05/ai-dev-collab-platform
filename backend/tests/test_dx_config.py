"""Configuration initialization must preserve private files and use fresh keys."""

import importlib.util
import os
import stat
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "init_env.py"
spec = importlib.util.spec_from_file_location("dx_init_env", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_initialize_profiles_without_overwriting(tmp_path: Path):
    (tmp_path / ".env.example").write_text("JWT_SECRET=GENERATE\nWEB_PORT=8080\n")
    (tmp_path / ".env.native.example").write_text("JWT_SECRET=GENERATE\nAPP_ENV=development\n")

    assert module.initialize(tmp_path, "native")
    native = tmp_path / ".env.native"
    generated = native.read_text()
    assert "GENERATE" not in generated
    assert len(generated.splitlines()[0].partition("=")[2]) >= 32
    assert not module.initialize(tmp_path, "native")
    assert native.read_text() == generated

    assert module.initialize(tmp_path, "docker")
    assert (tmp_path / ".env").read_text() != generated
    if os.name != "nt":
        assert native.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO) == 0
        assert native.stat().st_mode & stat.S_IRUSR
