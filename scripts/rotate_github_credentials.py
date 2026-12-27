"""Preview or apply repository-token rewrapping after adding a new first key."""

import argparse
import sys
from pathlib import Path

from sqlalchemy import select

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app import github_routes
from app.db import SessionLocal
from app.github_credentials import GitHubCredential, decrypt_token, keyring, rewrap

_ = github_routes.Connection  # Register the referenced table with SQLAlchemy metadata.

parser = argparse.ArgumentParser()
parser.add_argument("--apply", action="store_true", help="Commit rewrapping; default is dry run")
args = parser.parse_args()
primary = keyring()[0][0]
with SessionLocal.begin() as db:
    rows = db.scalars(select(GitHubCredential).where(GitHubCredential.revoked.is_(False))).all()
    pending = [row for row in rows if row.key_id != primary]
    # Validate every old key before updating any row. One failure aborts the transaction.
    for row in pending:
        decrypt_token(row, check_expiry=False)
    if args.apply:
        for row in pending:
            rewrap(row)
print(f"{'Rewrapped' if args.apply else 'Would rewrap'} {len(pending)} credentials")
