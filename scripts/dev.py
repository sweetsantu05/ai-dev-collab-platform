"""Local development launcher. No shell commands or implicit dependency installs."""

from __future__ import annotations

import argparse
import os
import shutil
import signal
import socket
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.request
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
LOGS = ROOT / ".devcollab" / "logs"


class StartError(Exception):
    """A safe, actionable launcher failure."""


def profile_environment(path: Path, parent: dict[str, str] | None = None) -> dict[str, str]:
    """Load the simple checked-in profile syntax; shell values take precedence."""
    env = dict(os.environ if parent is None else parent)
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        key, sep, value = line.partition("=")
        if not sep or not key.isidentifier():
            raise StartError(f"Invalid private profile entry at line {number}.")
        value = value.strip()
        if value[:1] in {"'", '"'} and value[-1:] == value[:1]:
            value = value[1:-1]
        env.setdefault(key, value)
    return env


def check_port(port: int) -> None:
    if not 1 <= port <= 65535:
        raise StartError("Ports must be between 1 and 65535.")
    try:
        with closing(socket.socket(socket.AF_INET, socket.SOCK_STREAM)) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("127.0.0.1", port))
    except OSError as exc:
        raise StartError(f"Port {port} is unavailable; choose another port or stop its owner.") from exc


def run_checked(args: list[str], *, cwd: Path, env: dict[str, str], label: str, timeout: int = 180) -> None:
    try:
        result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StartError(f"{label} could not complete. Check the installed tools and local permissions.") from exc
    if result.returncode:
        # Tool stderr may contain credentials from a private URL. Do not echo it.
        raise StartError(f"{label} failed (exit {result.returncode}). Inspect local output with secrets removed.")


def ensure_dependencies(env: dict[str, str], install: bool) -> tuple[Path, str]:
    if not (3, 12) <= sys.version_info[:2] < (3, 15):
        raise StartError("Use Python 3.12–3.14 for the backend.")
    uv = shutil.which("uv")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not uv or not npm or not shutil.which("node"):
        raise StartError("Native mode needs uv, Node.js and npm on PATH. Run scripts/doctor.py for details.")
    backend_python = BACKEND / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    vite = FRONTEND / "node_modules" / ".bin" / ("vite.cmd" if os.name == "nt" else "vite")
    if not (BACKEND / "uv.lock").is_file() or not (FRONTEND / "package-lock.json").is_file():
        raise StartError("A tracked dependency lockfile is missing; restore it before installation.")
    if install:
        print("Installing backend dependencies from uv.lock...")
        run_checked([uv, "sync", "--frozen"], cwd=BACKEND, env=env, label="uv sync", timeout=600)
        print("Installing frontend dependencies from package-lock.json...")
        run_checked([npm, "ci"], cwd=FRONTEND, env=env, label="npm ci", timeout=600)
    if not backend_python.is_file() or not vite.is_file():
        raise StartError("Project dependencies are incomplete. Retry with --install (PowerShell: -Install).")
    run_checked([str(backend_python), "-c", "import alembic, fastapi, uvicorn"], cwd=BACKEND, env=env,
                label="Backend dependency check", timeout=15)
    return backend_python, npm


def sqlite_database(env: dict[str, str]) -> Path:
    url = env.get("DATABASE_URL", "sqlite:///./devcollab.db")
    if not url.startswith("sqlite:///") or url == "sqlite:///:memory:":
        raise StartError("Native launcher requires a file-backed SQLite DATABASE_URL. Use Compose for PostgreSQL.")
    path = Path(url.removeprefix("sqlite:///"))
    return path if path.is_absolute() else BACKEND / path


def backup_database(path: Path) -> Path | None:
    if not path.exists():
        return None
    if not path.is_file():
        raise StartError("SQLite database target is not a regular file.")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    backup = path.with_name(path.name + f".{stamp}.bak")
    if backup.exists():
        raise StartError("A backup with this timestamp already exists; retry in a moment.")
    try:
        with (closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=5)) as source,
              closing(sqlite3.connect(backup)) as destination):
            source.backup(destination)
    except sqlite3.Error as exc:
        backup.unlink(missing_ok=True)
        raise StartError("SQLite backup failed; migration was not started. Check disk space and database access.") from exc
    return backup


def wait_http(url: str, process: subprocess.Popen[bytes], label: str, timeout: float = 45) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise StartError(f"{label} exited before it became ready. Check its local startup log.")
        try:
            with urllib.request.urlopen(url, timeout=1.5) as response:
                if response.status == 200:
                    return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.5)
    raise StartError(f"{label} did not become ready within {int(timeout)} seconds. Check its local startup log.")


def process_group_options() -> dict[str, bool | int]:
    return ({"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt"
            else {"start_new_session": True})


def stop_process(process: subprocess.Popen[bytes]) -> None:
    if process.poll() is not None:
        return
    if os.name == "nt":
        try:
            process.send_signal(signal.CTRL_BREAK_EVENT)
        except OSError:
            process.terminate()
    else:
        os.killpg(process.pid, signal.SIGTERM)
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)],
                           capture_output=True, check=False, timeout=8)
        else:
            os.killpg(process.pid, signal.SIGKILL)
        process.wait(timeout=5)


def rotate_log(path: Path) -> None:
    if path.is_file() and path.stat().st_size > 2 * 1024 * 1024:
        path.replace(path.with_name(path.name + ".1"))


@contextmanager
def migration_lock():
    path = ROOT / ".devcollab" / "migration.lock"
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError as exc:
        raise StartError("A migration lock exists. Check for another launcher before removing a stale lock.") from exc
    try:
        with os.fdopen(fd, "w") as stream:
            stream.write(str(os.getpid()))
        yield
    finally:
        path.unlink(missing_ok=True)


def native_start(frontend_port: int, backend_port: int, install: bool) -> None:
    from init_env import initialize

    initialize(ROOT, "native")
    env = profile_environment(ROOT / ".env.native")
    if env.get("APP_ENV", "development") not in {"development", "test"}:
        raise StartError("Native launcher requires APP_ENV=development or test.")
    if len(env.get("JWT_SECRET", "")) < 32:
        raise StartError("JWT_SECRET must contain at least 32 characters in the native profile or shell.")
    database = sqlite_database(env)
    if database.parent.resolve() != BACKEND.resolve() and not database.parent.is_dir():
        raise StartError("The configured SQLite parent directory does not exist.")
    if frontend_port == backend_port:
        raise StartError("Frontend and backend ports must differ.")
    check_port(backend_port)
    check_port(frontend_port)
    backend_python, npm = ensure_dependencies(env, install)
    env["FRONTEND_ORIGIN"] = f"http://127.0.0.1:{frontend_port}"
    env["API_PROXY_TARGET"] = f"http://127.0.0.1:{backend_port}"
    LOGS.mkdir(parents=True, mode=0o700, exist_ok=True)
    with migration_lock():
        backup = backup_database(database)
        if backup:
            print(f"Backed up existing SQLite database to {backup}.")
        print("Applying Alembic migrations...")
        run_checked([str(backend_python), "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env,
                    label="Alembic migration", timeout=120)
        print("Alembic migration completed.")
    backend: subprocess.Popen[bytes] | None = None
    frontend: subprocess.Popen[bytes] | None = None
    rotate_log(LOGS / "backend.log")
    rotate_log(LOGS / "frontend.log")
    with (LOGS / "backend.log").open("ab") as backend_log, (LOGS / "frontend.log").open("ab") as frontend_log:
        try:
            backend = subprocess.Popen([str(backend_python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                        "--port", str(backend_port), "--no-access-log"], cwd=BACKEND, env=env,
                                       stdout=backend_log, stderr=subprocess.STDOUT,
                                       **process_group_options())
            wait_http(f"http://127.0.0.1:{backend_port}/health/ready", backend, "Backend")
            frontend = subprocess.Popen([npm, "run", "dev", "--", "--host", "127.0.0.1", "--port",
                                         str(frontend_port), "--strictPort"], cwd=FRONTEND, env=env,
                                        stdout=frontend_log, stderr=subprocess.STDOUT,
                                        **process_group_options())
            wait_http(f"http://127.0.0.1:{frontend_port}/", frontend, "Frontend")
            print(f"Native development ready: http://127.0.0.1:{frontend_port}/")
            print(f"Backend readiness: http://127.0.0.1:{backend_port}/health/ready")
            print(f"Logs: {LOGS}. Press Ctrl+C to stop launcher-owned processes.")
            while backend.poll() is None and frontend.poll() is None:
                time.sleep(1)
            raise StartError("A service exited. Inspect the application-owned logs.")
        finally:
            if frontend:
                stop_process(frontend)
            if backend:
                stop_process(backend)


def docker_start(web_port: int, override: Path | None = None) -> None:
    from init_env import initialize

    docker = shutil.which("docker")
    if not docker:
        raise StartError("Docker CLI is unavailable. Install an approved Docker Engine or use native mode.")
    if override and not override.is_file():
        raise StartError("The Compose override file does not exist.")
    compose = [docker, "compose", "-f", str(ROOT / "compose.yaml")]
    if override:
        compose.extend(["-f", str(override.resolve())])
    check_port(web_port)
    initialize(ROOT, "docker")
    env = dict(os.environ, WEB_PORT=str(web_port))
    run_checked([docker, "info", "--format", "{{.ServerVersion}}"], cwd=ROOT, env=env,
                label="Docker engine check", timeout=15)
    run_checked([docker, "compose", "version"], cwd=ROOT, env=env,
                label="Docker Compose check", timeout=15)
    run_checked([*compose, "config", "--quiet"], cwd=ROOT, env=env,
                label="Compose configuration", timeout=15)
    print("Starting application-owned Compose services and waiting for health checks...")
    run_checked([*compose, "up", "--detach", "--build", "--wait", "--wait-timeout", "180"],
                cwd=ROOT, env=env, label="Compose startup", timeout=900)
    run_checked([*compose, "exec", "-T", "backend", "python", "-c",
                 "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3)"],
                cwd=ROOT, env=env, label="Backend readiness", timeout=12)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{web_port}/", timeout=5) as response:
            if response.status != 200:
                raise StartError("Compose frontend is running but did not return HTTP 200.")
    except (OSError, urllib.error.URLError) as exc:
        raise StartError("Compose frontend is unavailable. Inspect docker compose ps and logs.") from exc
    print(f"Full infrastructure ready: http://127.0.0.1:{web_port}/")
    print("Use docker compose stop to stop only this project's services; named volumes are preserved.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the existing DevCollab development stack.")
    parser.add_argument("--mode", choices=("native", "docker"), default="native")
    parser.add_argument("--frontend-port", type=int)
    parser.add_argument("--backend-port", type=int, default=8000)
    parser.add_argument("--install", action="store_true", help="Install locked project dependencies explicitly")
    parser.add_argument("--compose-override", type=Path, help="Optional local Compose overlay for build trust or ports")
    args = parser.parse_args()
    try:
        if args.mode == "docker":
            docker_start(args.frontend_port or 8080, args.compose_override)
        else:
            native_start(args.frontend_port or 5173, args.backend_port, args.install)
    except KeyboardInterrupt:
        print("Stopping launcher-owned services.")
        return 0
    except StartError as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
