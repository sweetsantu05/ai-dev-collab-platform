"""Resource reporting never traverses symlinks or removes source data."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "footprint.py"
spec = importlib.util.spec_from_file_location("dx_footprint", SCRIPT)
assert spec and spec.loader
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_report_reads_generated_paths_without_mutation(tmp_path: Path):
    cache = tmp_path / "frontend" / "node_modules"
    cache.mkdir(parents=True)
    fixture = cache / "synthetic.bin"
    fixture.write_bytes(b"abc")
    private = tmp_path / "backend" / "devcollab.db"
    private.parent.mkdir()
    private.write_bytes(b"database")
    sizes = module.report(tmp_path)
    assert sizes["frontend/node_modules"] == 3
    assert private.read_bytes() == b"database"
    assert fixture.read_bytes() == b"abc"
