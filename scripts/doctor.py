"""Read-only preflight for native and Compose development.

Uses only the Python standard library and never prints configuration values.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import platform
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
GIB = 1024**3


def finding(name: str, status: str, detail: str, fix: str = "") -> dict[str, str]:
    return {"name": name, "status": status, "detail": detail, "fix": fix}


def command(args: list[str], *, cwd: Path = ROOT, timeout: int = 5) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        if result.returncode != 0:
            return False, ""
        lines = (result.stdout or result.stderr).strip().splitlines()
        return True, lines[0][:80] if lines else ""
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return False, ""


def tool(name: str, candidates: tuple[str, ...], *, required: bool = True) -> dict[str, str]:
    executable = next((shutil.which(candidate) for candidate in candidates if shutil.which(candidate)), None)
    if not executable:
        return finding(
            name, "FAIL" if required else "OPTIONAL", "Unavailable on PATH.",
            f"Install {name} using an approved source, then reopen the terminal." if required else "",
        )
    ok, version = command([executable, "--version"])
    if not ok:
        return finding(name, "FAIL" if required else "WARNING", "Found but could not launch.",
                       "Check executable permissions or organizational application control.")
    match = re.search(r"\d+(?:\.\d+){1,3}", version)
    return finding(name, "PASS", "Version " + match.group(0) if match else "Executable responds.")


def migration_heads() -> set[str]:
    revisions: set[str] = set()
    parents: set[str] = set()
    for path in (BACKEND / "migrations" / "versions").glob("*.py"):
        assignments = {}
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name) and target.id in {"revision", "down_revision"}:
                        assignments[target.id] = ast.literal_eval(node.value)
        revision = assignments.get("revision")
        if isinstance(revision, str):
            revisions.add(revision)
        previous = assignments.get("down_revision")
        if isinstance(previous, str):
            parents.add(previous)
        elif isinstance(previous, (tuple, list)):
            parents.update(item for item in previous if isinstance(item, str))
    return revisions - parents


def sqlite_status(database_url: str, heads: set[str]) -> dict[str, str]:
    raw = unquote(database_url.removeprefix("sqlite:///"))
    if raw == ":memory:":
        return finding("Database", "WARNING", "In-memory SQLite loses data at exit.",
                       "Use a private file-backed SQLite URL for normal development.")
    path = Path(raw)
    if not path.is_absolute():
        path = BACKEND / path
    if not path.exists():
        return finding("Database", "WARNING", "SQLite file is absent; this may be a fresh checkout.",
                       "Run the documented Alembic upgrade before starting the API. Do not create tables manually.")
    if not path.is_file():
        return finding("Database", "FAIL", "SQLite target is not a file.",
                       "Correct DATABASE_URL or choose a writable database file path.")
    try:
        uri = path.resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db:
            db.execute("PRAGMA query_only=ON")
            applied = {row[0] for row in db.execute("SELECT version_num FROM alembic_version")}
            db.execute("SELECT id FROM users LIMIT 1")
    except sqlite3.Error as exc:
        category = "Missing schema or unreadable SQLite file" if "no such table" in str(exc).lower() else "SQLite connection unavailable"
        return finding("Database", "FAIL", category + ".",
                       "Check the file path and permissions, then run Alembic. Preserve existing data.")
    if applied != heads:
        return finding("Database", "FAIL", "Alembic revision does not match the checked-out source.",
                       "Back up the database, then run Alembic upgrade head with the same DATABASE_URL as the API.")
    return finding("Database", "PASS", "SQLite opens read-only and the Alembic head matches.")


POSTGRES_PROBE = """
import json, os
try:
    from sqlalchemy import create_engine, text
    engine = create_engine(os.environ['DATABASE_URL'], hide_parameters=True, connect_args={'connect_timeout': 3})
    with engine.connect() as connection:
        applied = [row[0] for row in connection.execute(text('SELECT version_num FROM alembic_version'))]
        connection.execute(text('SELECT id FROM users LIMIT 1'))
    print(json.dumps({'ok': True, 'applied': applied}))
except Exception as exc:
    original = getattr(exc, 'orig', None)
    print(json.dumps({'ok': False, 'kind': type(exc).__name__, 'sqlstate': getattr(original, 'sqlstate', None)}))
"""


def postgres_status(python: Path, heads: set[str]) -> dict[str, str]:
    if not python.is_file():
        return finding("Database", "WARNING", "PostgreSQL probe needs installed backend dependencies.",
                       "Run uv sync --frozen in backend, then rerun the doctor.")
    try:
        result = subprocess.run(
            [str(python), "-c", POSTGRES_PROBE], cwd=BACKEND, capture_output=True,
            text=True, timeout=6, check=False,
        )
        probe = json.loads(result.stdout.strip()) if result.returncode == 0 else {}
    except (OSError, subprocess.TimeoutExpired, ValueError):
        probe = {}
    if probe.get("ok"):
        if set(probe.get("applied", [])) == heads:
            return finding("Database", "PASS", "PostgreSQL connection and Alembic head match.")
        return finding("Database", "FAIL", "PostgreSQL schema is missing or migrations are pending.",
                       "Back up the database, then run Alembic upgrade head with this DATABASE_URL.")
    code = probe.get("sqlstate")
    detail = (
        "PostgreSQL authentication failed." if code == "28P01" else
        "PostgreSQL database does not exist." if code == "3D000" else
        "PostgreSQL schema is missing or migrations are pending." if code == "42P01" else
        "PostgreSQL connection pool is exhausted." if code == "53300" else
        "PostgreSQL connection or schema check failed."
    )
    return finding("Database", "FAIL", detail,
                   "Check the server, DATABASE_URL, credentials and migration state without sharing the URL.")


def port_status(name: str, port: int) -> dict[str, str]:
    if not 1 <= port <= 65535:
        return finding(name, "FAIL", "Port must be between 1 and 65535.", "Choose a valid port.")
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            probe.bind(("127.0.0.1", port))
    except OSError:
        return finding(name, "WARNING", f"Local port {port} is occupied or unavailable.",
                       "Choose another port or stop only the application process that owns it.")
    return finding(name, "PASS", f"Local port {port} is available.")


def compose_web_port() -> int:
    configured = os.getenv("WEB_PORT")
    if configured is None:
        try:
            for line in (ROOT / ".env").read_text(encoding="utf-8").splitlines():
                if line.startswith("WEB_PORT="):
                    configured = line.partition("=")[2].strip().strip('"\'')
                    break
        except OSError:
            pass
    return int(configured) if configured and configured.isdecimal() else 8080


def disk_status(free_bytes: int) -> dict[str, str]:
    free = free_bytes / GIB
    return finding("Disk", "FAIL" if free < 1 else "WARNING" if free < 3 else "PASS",
                   f"{free:.1f} GiB free on the checkout filesystem.",
                   "Free space using approved cleanup; preserve databases and other projects." if free < 3 else "")


def python_status(version: tuple[int, int], version_text: str) -> dict[str, str]:
    return finding("Python", "PASS" if (3, 12) <= version < (3, 15) else "FAIL",
                   version_text, "Use Python 3.12–3.14 for the backend.")


def inspect(mode: str, backend_port: int, frontend_port: int) -> list[dict[str, str]]:
    results = [finding("Platform", "PASS", f"{platform.system()} {platform.machine()}"),
               python_status(sys.version_info[:2], platform.python_version()),
               tool("Git", ("git",)),
               tool("uv", ("uv",), required=mode == "native"),
               tool("Node.js", ("node",), required=mode == "native"),
               tool("npm", ("npm.cmd", "npm"), required=mode == "native")]
    node = next((item for item in results if item["name"] == "Node.js"), None)
    if mode == "native" and node and node["status"] == "PASS":
        ok, version = command([shutil.which("node") or "node", "--version"])
        major = int(version.lstrip("v").split(".")[0]) if ok and version.lstrip("v").split(".")[0].isdigit() else 0
        if major != 24:
            node.update(status="WARNING", detail=f"Node major {major or 'unknown'} differs from tested Node 24.",
                        fix="Use Node.js 24 for the reproducible frontend workflow.")
    results.append(disk_status(shutil.disk_usage(ROOT).free))
    venv_python = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if mode == "native":
        backend_lock = (BACKEND / "uv.lock").is_file()
        frontend_lock = (FRONTEND / "package-lock.json").is_file()
        results.append(finding("Backend lockfile", "PASS" if backend_lock else "FAIL",
                               "uv.lock is present." if backend_lock else "uv.lock is missing.",
                               "" if backend_lock else "Restore the tracked backend lockfile before installing dependencies."))
        results.append(finding("Frontend lockfile", "PASS" if frontend_lock else "FAIL",
                               "package-lock.json is present." if frontend_lock else "package-lock.json is missing.",
                               "" if frontend_lock else "Restore the tracked frontend lockfile before npm ci."))
        ok, _ = command([str(venv_python), "-c", "import fastapi, alembic, sqlalchemy, celery, cryptography, httpx, pgvector"], cwd=BACKEND) if venv_python.is_file() else (False, "")
        results.append(finding("Backend dependencies", "PASS" if ok else "FAIL",
                               "Installed in the project virtual environment." if ok else "Missing or incomplete project virtual environment.",
                               "Run uv sync --frozen from backend; use module entry points if launchers are blocked." if not ok else ""))
        vite = FRONTEND / "node_modules" / ".bin" / ("vite.cmd" if os.name == "nt" else "vite")
        npm_executable = shutil.which("npm.cmd") or shutil.which("npm")
        npm_ok, _ = command([npm_executable, "ls", "--depth=0"], cwd=FRONTEND, timeout=12) if vite.is_file() and npm_executable else (False, "")
        results.append(finding("Frontend dependencies", "PASS" if npm_ok else "FAIL",
                               "Installed package tree and Vite launcher are present." if npm_ok else "Frontend package tree is missing or incomplete.",
                               "Stop checkout-owned watchers and rerun npm.cmd ci from frontend." if not npm_ok else ""))
        results.append(finding("Native configuration", "WARNING" if not os.getenv("JWT_SECRET") else "PASS",
                               "JWT signing key is not set; sessions will reset after API restart." if not os.getenv("JWT_SECRET") else "JWT signing key is present.",
                               "Set a private persistent JWT_SECRET in the native process environment." if not os.getenv("JWT_SECRET") else ""))
        database_url = os.getenv("DATABASE_URL", "sqlite:///./devcollab.db")
        try:
            heads = migration_heads()
            results.append(sqlite_status(database_url, heads) if database_url.startswith("sqlite:///") else
                           postgres_status(venv_python, heads) if database_url.startswith("postgresql") else
                           finding("Database", "FAIL", "Unsupported database URL scheme.",
                                   "Use a supported SQLite or PostgreSQL DATABASE_URL."))
        except (OSError, SyntaxError, ValueError):
            results.append(finding("Database", "FAIL", "Migration source could not be inspected.",
                                   "Check the backend migration files in this checkout."))
        results.extend((port_status("Backend port", backend_port), port_status("Frontend port", frontend_port)))
    else:
        results.append(finding("Compose configuration", "PASS" if (ROOT / ".env").is_file() else "FAIL",
                               "Private Compose .env exists." if (ROOT / ".env").is_file() else "Private Compose .env is missing.",
                               "Run python scripts/init_env.py; existing .env will be preserved." if not (ROOT / ".env").is_file() else ""))
        results.append(port_status("Web port", frontend_port))
    docker = tool("Docker CLI", ("docker",), required=mode == "docker")
    results.append(docker)
    if docker["status"] == "PASS":
        ok, _ = command([shutil.which("docker") or "docker", "info", "--format", "{{.ServerVersion}}"], timeout=4)
        results.append(finding("Docker engine", "PASS" if ok else "FAIL" if mode == "docker" else "OPTIONAL",
                               "Docker engine responds." if ok else "Docker engine is unavailable.",
                               "Start Docker Desktop/Engine through approved tooling." if not ok and mode == "docker" else ""))
        ok, version = command([shutil.which("docker") or "docker", "compose", "version"])
        compose_version = re.search(r"\d+(?:\.\d+){1,3}", version)
        results.append(finding("Docker Compose", "PASS" if ok else "FAIL" if mode == "docker" else "OPTIONAL",
                               "Version " + compose_version.group(0) if ok and compose_version else "Compose v2 is unavailable.",
                               "Install the Docker Compose v2 plugin." if not ok and mode == "docker" else ""))
        if mode == "docker" and ok and (ROOT / ".env").is_file():
            valid, _ = command([shutil.which("docker") or "docker", "compose", "config", "--quiet"])
            results.append(finding("Compose settings", "PASS" if valid else "FAIL",
                                   "Compose configuration parses." if valid else "Compose configuration is invalid.",
                                   "Check required private .env entries without posting their values." if not valid else ""))
            running, _ = command([shutil.which("docker") or "docker", "compose", "exec", "-T", "postgres", "pg_isready", "-U", "devcollab", "-d", "devcollab"])
            results.append(finding("PostgreSQL service", "PASS" if running else "OPTIONAL",
                                   "Compose PostgreSQL responds." if running else "Compose PostgreSQL is not running yet.",
                                   "Start the application stack after configuration checks." if not running else ""))
    if platform.system() == "Windows":
        wsl = shutil.which("wsl.exe") or shutil.which("wsl")
        if mode == "docker":
            ok, _ = command([wsl, "--status"], timeout=4) if wsl else (False, "")
            results.append(finding("WSL", "PASS" if ok else "WARNING",
                                   "WSL responds." if ok else "WSL2 availability is unverified.",
                                   "Check virtualization and WSL2 through approved Windows settings." if not ok else ""))
        else:
            results.append(finding("WSL", "NOT APPLICABLE", "Native mode does not require WSL."))
    else:
        results.append(finding("WSL", "NOT APPLICABLE", "This host is not Windows."))
    provider = os.getenv("AI_PROVIDER", "demo")
    results.append(finding("AI provider", "PASS" if provider == "demo" else "WARNING" if provider == "openai" and not os.getenv("OPENAI_API_KEY") else "OPTIONAL",
                           "Deterministic demo provider selected." if provider == "demo" else "External provider selected; credentials are not displayed.",
                           "Configure an approved provider key or use demo mode." if provider == "openai" and not os.getenv("OPENAI_API_KEY") else ""))
    results.append(finding("Embeddings", "OPTIONAL", "Semantic/vector processing requires PostgreSQL and explicit provider configuration."))
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only DevCollab development preflight")
    parser.add_argument("--mode", choices=("native", "docker"), default="native")
    parser.add_argument("--backend-port", type=int, default=8000)
    parser.add_argument("--frontend-port", type=int, default=None)
    parser.add_argument("--json", action="store_true", help="Emit machine-readable findings")
    args = parser.parse_args(argv)
    frontend_port = args.frontend_port if args.frontend_port is not None else (5173 if args.mode == "native" else compose_web_port())
    results = inspect(args.mode, args.backend_port, frontend_port)
    output = {"mode": args.mode, "ok": not any(item["status"] == "FAIL" for item in results),
              "findings": results}
    if args.json:
        print(json.dumps(output, indent=2))
    else:
        print(f"DevCollab doctor — {args.mode} mode")
        for item in results:
            print(f"{item['status']:14} {item['name']}: {item['detail']}")
            if item["fix"] and item["status"] in {"FAIL", "WARNING"}:
                print(f"{'':14} Fix: {item['fix']}")
    return 0 if output["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
