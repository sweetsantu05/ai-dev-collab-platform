"""Create a private local environment file without replacing existing settings."""

import argparse
import os
import secrets
from pathlib import Path


def initialize(repo: Path, mode: str) -> bool:
    """Create one private profile atomically without reading or replacing existing values."""
    name, template_name = (".env.native", ".env.native.example") if mode == "native" else (".env", ".env.example")
    destination = repo / name
    template = (repo / template_name).read_text()
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print(f"Using existing {name}.")
        return False
    with os.fdopen(fd, "w") as target:
        for line in template.splitlines():
            if line.endswith("=GENERATE"):
                line = line.removesuffix("GENERATE") + secrets.token_hex(32)
            print(line, file=target)
    print(f"Created {name} with private local credentials.")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Create a private local configuration once.")
    parser.add_argument("--mode", choices=("native", "docker"), default="docker")
    args = parser.parse_args()
    initialize(Path(__file__).resolve().parents[1], args.mode)


if __name__ == "__main__":
    main()
