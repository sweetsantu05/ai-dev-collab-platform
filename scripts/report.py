"""Write a shareable preflight report without environment values or raw logs."""

import argparse
import json
import os
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from doctor import compose_web_port, inspect

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / ".devcollab" / "diagnostics.json"


def commit_sha() -> str | None:
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                text=True, timeout=3, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = result.stdout.strip()
    return value if result.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", value) else None


def create_report(mode: str) -> dict:
    findings = inspect(mode, 8000, 5173 if mode == "native" else compose_web_port())
    return {"created_utc": datetime.now(UTC).isoformat(), "mode": mode,
            "commit": commit_sha(), "findings": findings,
            "note": "No environment values, tool output or application logs are included. Review before sharing."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("native", "docker"), default="native")
    args = parser.parse_args()
    REPORT.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(REPORT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as output:
        json.dump(create_report(args.mode), output, indent=2)
        output.write("\n")
    print(f"Wrote sanitized diagnostics to {REPORT}. Review the file before sharing.")


if __name__ == "__main__":
    main()
