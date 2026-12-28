"""Read-only size report for DevCollab's generated development files."""

import argparse
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GENERATED = (
    "backend/.venv",
    "frontend/node_modules",
    "frontend/dist",
    "frontend/test-results",
    "frontend/playwright-report",
    ".devcollab/logs",
)


def directory_size(path: Path) -> int:
    if not path.exists() or path.is_symlink():
        return 0
    total = 0
    for base, dirs, files in os.walk(path, followlinks=False):
        dirs[:] = [name for name in dirs if not (Path(base) / name).is_symlink()]
        for name in files:
            file = Path(base) / name
            try:
                if not file.is_symlink():
                    total += file.stat().st_size
            except OSError:
                continue
    return total


def report(root: Path = ROOT) -> dict[str, int]:
    return {name: directory_size(root / name) for name in GENERATED}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    sizes = report()
    if args.json:
        print(json.dumps({"bytes": sizes, "read_only": True}, indent=2))
    else:
        print("DevCollab generated files (read-only inspection)")
        for name, size in sizes.items():
            print(f"{size / 1024**2:7.1f} MiB  {name}")
        print("No files, containers or volumes were removed.")


if __name__ == "__main__":
    main()
