"""Create a private Compose environment file. Existing settings are preserved."""

from pathlib import Path
import os
import secrets


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    try:
        fd = os.open(repo / ".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        print("Using existing .env.")
        return
    template = (repo / ".env.example").read_text()
    with os.fdopen(fd, "w") as target:
        for line in template.splitlines():
            if line.endswith("=GENERATE"):
                line = line.removesuffix("GENERATE") + secrets.token_hex(32)
            print(line, file=target)
    print("Created .env with private local credentials.")


if __name__ == "__main__":
    main()
