"""Local development launcher. No shell commands or implicit dependency installs."""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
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
STATE = ROOT / ".devcollab" / "state.json"


class StartError(Exception):
    """A safe, actionable launcher failure."""


def read_state() -> dict | None:
    try:
        record = json.loads(STATE.read_text(encoding="utf-8"))
        return record if isinstance(record, dict) else None
    except (OSError, ValueError):
        return None


def process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        handle = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
        if handle:
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def contact(record: dict, action: str) -> dict | None:
    try:
        with socket.create_connection(("127.0.0.1", int(record["control_port"])), timeout=2) as client:
            client.sendall(json.dumps({"token": record["token"], "action": action}).encode() + b"\n")
            client.settimeout(2)
            response = client.recv(1024)
            result = json.loads(response)
            return result if isinstance(result, dict) and result.get("ok") else None
    except (OSError, KeyError, TypeError, ValueError):
        return None


def current_native() -> dict | None:
    record = read_state()
    if not record:
        return None
    if contact(record, "status"):
        return record
    try:
        pid = int(record.get("pid", 0))
    except (TypeError, ValueError):
        pid = 0
    if not process_exists(pid):
        STATE.unlink(missing_ok=True)
        print("Removed stale launcher state; no process was terminated.")
        return None
    raise StartError("Launcher state exists but its control channel is unavailable. Inspect the recorded process before retrying.")


def native_control(action: str) -> None:
    record = current_native()
    if not record:
        print("Native launcher is stopped.")
        return
    response = contact(record, action)
    if not response:
        raise StartError("The native launcher did not acknowledge the request.")
    if action == "status":
        print(f"Native launcher running: PID {record['pid']}; frontend port {record['frontend_port']}; backend port {record['backend_port']}.")
    else:
        print("Stop requested from the verified launcher; its child processes are shutting down.")


def control_loop(server: socket.socket, token: str, backend: subprocess.Popen[bytes],
                 frontend: subprocess.Popen[bytes]) -> None:
    server.settimeout(1)
    while backend.poll() is None and frontend.poll() is None:
        try:
            client, _ = server.accept()
        except TimeoutError:
            continue
        with client:
            client.settimeout(2)
            try:
                request = json.loads(client.recv(512))
            except (OSError, ValueError):
                continue
            if not isinstance(request, dict) or request.get("token") != token:
                client.sendall(b'{"ok": false}\n')
                continue
            action = request.get("action")
            client.sendall(json.dumps({"ok": action in {"status", "stop"}}).encode() + b"\n")
            if action == "stop":
                print("Stop requested through launcher control channel.")
                return
    raise StartError("A service exited. Inspect the application-owned logs.")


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
        detail = (migration_problem(result.stdout + result.stderr) if label == "Alembic migration" else
                  dependency_problem(label, result.stdout + result.stderr))
        raise StartError(f"{label} failed (exit {result.returncode}). {detail}")


def dependency_problem(label: str, output: str) -> str:
    lower = output.lower()
    if "enospc" in lower or "no space left" in lower:
        return "Insufficient disk space. Free approved caches or old build output, preserving databases and user files."
    if "eperm" in lower or "eacces" in lower or "permission denied" in lower:
        return "A dependency file may be locked or blocked. Stop only watchers from this checkout and retry; keep security controls enabled."
    if "certificate verify failed" in lower or "self-signed certificate" in lower:
        return "TLS trust failed. Configure your approved CA trust for the package tool; do not disable verification."
    if "unsupported engine" in lower or "ebadengine" in lower:
        return "The Node.js runtime is incompatible with the lockfile. Use Node.js 24."
    if label == "npm ci":
        return "npm ci did not finish. Inspect sanitized npm output, then retry after stopping this checkout's watchers."
    if label == "uv sync":
        return "uv sync did not finish. Check Python compatibility and retry with the tracked uv.lock."
    if label == "Frontend dependency check":
        return "The frontend package tree is incomplete. Stop this checkout's watchers and retry with --install."
    if label == "Backend dependency check":
        return "The backend environment is incomplete. Retry with --install using the tracked uv.lock."
    if label == "Demo seed":
        return "Synthetic seeding stopped. Check captured mail, demo AI and the local API; existing user data was not reset."
    return "Inspect local tool output after removing credentials."


def node_version(executable: str, env: dict[str, str]) -> tuple[int, int, int]:
    try:
        result = subprocess.run([executable, "--version"], env=env, capture_output=True,
                                text=True, timeout=5, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StartError("Node.js was found but could not launch. Check application control and PATH.") from exc
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", result.stdout.strip()) if result.returncode == 0 else None
    if not match:
        raise StartError("Node.js did not report a usable version.")
    version = tuple(int(part) for part in match.groups())
    if not ((version[0] == 22 and version >= (22, 12, 0)) or
            version[0] == 24 or (version[0] >= 26 and version[0] % 2 == 0)):
        raise StartError("This lockfile requires Node.js 22.12+ or 24+ on a supported even release. Node.js 24 is tested.")
    return version


def ensure_dependencies(env: dict[str, str], install: bool) -> tuple[Path, str]:
    if not (3, 12) <= sys.version_info[:2] < (3, 15):
        raise StartError("Use Python 3.12–3.14 for the backend.")
    uv = shutil.which("uv")
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    node = shutil.which("node")
    if not uv or not npm or not node:
        raise StartError("Native mode needs uv, Node.js and npm on PATH. Run scripts/doctor.py for details.")
    node_version(node, env)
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
    run_checked([npm, "ls", "--depth=0"], cwd=FRONTEND, env=env,
                label="Frontend dependency check", timeout=30)
    return backend_python, npm


def prepare_demo(env: dict[str, str]) -> None:
    if env.get("APP_ENV") != "development" or env.get("AI_PROVIDER", "demo") != "demo":
        raise StartError("Synthetic seeding requires APP_ENV=development and AI_PROVIDER=demo.")
    capture = ROOT / ".devcollab" / "demo-mail"
    capture.mkdir(parents=True, mode=0o700, exist_ok=True)
    env["MAIL_CAPTURE_DIR"] = str(capture)
    password = env.get("DEVCOLLAB_DEMO_PASSWORD", "")
    if not password:
        credentials = ROOT / ".devcollab" / "demo-credentials.json"
        if credentials.exists():
            try:
                password = json.loads(credentials.read_text(encoding="utf-8"))["password"]
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise StartError("Private demo credentials are unreadable; inspect the file before retrying.") from exc
        else:
            password = secrets.token_urlsafe(24)
            try:
                fd = os.open(credentials, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            except FileExistsError as exc:
                raise StartError("Private demo credentials were created concurrently; retry startup.") from exc
            with os.fdopen(fd, "w") as stream:
                json.dump({"lead": "demo-portfolio-lead@example.org", "teammate": "demo-portfolio-dev@example.org",
                           "password": password}, stream)
        print(f"Synthetic demo credentials are stored privately at {credentials}.")
    if len(password) < 12:
        raise StartError("DEVCOLLAB_DEMO_PASSWORD must be at least 12 characters for synthetic seeding.")
    env["DEVCOLLAB_DEMO_PASSWORD"] = password


def sqlite_database(env: dict[str, str]) -> Path:
    url = env.get("DATABASE_URL", "sqlite:///./devcollab.db")
    if not url.startswith("sqlite:///") or url == "sqlite:///:memory:":
        raise StartError("Native launcher requires a file-backed SQLite DATABASE_URL. Use Compose for PostgreSQL.")
    path = Path(url.removeprefix("sqlite:///"))
    return path if path.is_absolute() else BACKEND / path


def validate_native_config(env: dict[str, str]) -> None:
    if env.get("APP_ENV", "development") not in {"development", "test"}:
        raise StartError("Native launcher requires APP_ENV=development or test.")
    if len(env.get("JWT_SECRET", "")) < 32:
        raise StartError("JWT_SECRET must contain at least 32 characters in the native profile or shell.")
    if env.get("INTEL_JOB_MODE", "local") != "local":
        raise StartError("Native launcher requires INTEL_JOB_MODE=local. Use full infrastructure for Celery jobs.")
    provider = env.get("AI_PROVIDER", "demo")
    if provider not in {"demo", "openai"}:
        raise StartError("AI_PROVIDER must be demo or openai.")
    if provider == "openai" and (not env.get("OPENAI_API_KEY") or not env.get("OPENAI_MODEL")):
        raise StartError("OpenAI mode requires OPENAI_API_KEY and OPENAI_MODEL in private configuration.")
    embedding = env.get("EMBEDDING_PROVIDER", "disabled")
    if embedding not in {"disabled", "demo", "openai"}:
        raise StartError("EMBEDDING_PROVIDER must be disabled, demo or openai.")
    if embedding == "openai" and not env.get("EMBEDDING_API_KEY"):
        raise StartError("External embeddings require EMBEDDING_API_KEY in private configuration.")


def database_state(path: Path) -> str:
    """Inspect the SQLite revision and required table without creating a file."""
    from doctor import migration_heads

    if not path.exists():
        return "fresh"
    if not path.is_file():
        raise StartError("SQLite target exists but is not a regular file.")
    try:
        with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=3)) as database:
            try:
                revisions = {row[0] for row in database.execute("SELECT version_num FROM alembic_version")}
            except sqlite3.OperationalError as exc:
                if "no such table" in str(exc).lower():
                    return "unversioned"
                raise
            if revisions != migration_heads():
                return "pending"
            try:
                database.execute("SELECT id FROM users LIMIT 1")
            except sqlite3.OperationalError as exc:
                if "no such table" in str(exc).lower():
                    return "missing-schema"
                raise
    except sqlite3.Error as exc:
        raise StartError("SQLite database cannot be read. Check path, file access and database locks.") from exc
    return "ready"


def migration_problem(output: str) -> str:
    """Return a fixed safe category; never forward database URLs or tool output."""
    lower = output.lower()
    if "database is locked" in lower:
        return "SQLite is locked by another writer. Stop only the application process that owns it and retry."
    if "readonly database" in lower or "permission denied" in lower:
        return "Database write access was denied. Check file and parent directory permissions."
    if "unable to open database file" in lower:
        return "The database path cannot be opened. Check its parent directory and DATABASE_URL."
    if "no space left" in lower or "disk full" in lower:
        return "Disk space is insufficient. Preserve the database and free approved space before retrying."
    if "can't locate revision" in lower:
        return "The database revision is unknown to this checkout. Use the matching code or a reviewed migration path."
    return "Inspect the migration output locally after removing credentials; the existing data was not reset."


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


def log_event(message: str) -> None:
    """Record only launcher-authored status text; never raw tool output or configuration."""
    try:
        LOGS.mkdir(parents=True, mode=0o700, exist_ok=True)
        path = LOGS / "startup.log"
        rotate_log(path)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(f"{datetime.now(UTC).isoformat()} {message}\n")
    except OSError:
        print("Warning: startup log is unavailable; check disk space and checkout permissions.", file=sys.stderr)


def write_state(record: dict) -> None:
    STATE.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    temporary = STATE.with_name(STATE.name + "." + secrets.token_hex(6) + ".tmp")
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(record, stream)
        os.replace(temporary, STATE)
    finally:
        temporary.unlink(missing_ok=True)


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


def native_start(frontend_port: int, backend_port: int, install: bool, seed_demo: bool = False) -> None:
    from init_env import initialize

    if current_native():
        raise StartError("Native launcher is already running. Use status or stop before starting again.")
    initialize(ROOT, "native")
    env = profile_environment(ROOT / ".env.native")
    validate_native_config(env)
    if seed_demo:
        prepare_demo(env)
    database = sqlite_database(env)
    if database.parent.resolve() != BACKEND.resolve() and not database.parent.is_dir():
        raise StartError("The configured SQLite parent directory does not exist.")
    if frontend_port == backend_port:
        raise StartError("Frontend and backend ports must differ.")
    check_port(backend_port)
    check_port(frontend_port)
    backend_python, npm = ensure_dependencies(env, install)
    log_event("Native dependencies validated; locked install " + ("requested" if install else "not requested") + ".")
    env["FRONTEND_ORIGIN"] = f"http://127.0.0.1:{frontend_port}"
    env["API_PROXY_TARGET"] = f"http://127.0.0.1:{backend_port}"
    LOGS.mkdir(parents=True, mode=0o700, exist_ok=True)
    with migration_lock():
        state = database_state(database)
        if state == "missing-schema":
            raise StartError("SQLite reports the current Alembic head but required tables are missing. Preserve data and inspect the database manually.")
        if state != "ready":
            backup = backup_database(database)
            if backup:
                print(f"Backed up existing SQLite database to {backup}.")
            print(f"Applying Alembic migrations ({state})...")
            run_checked([str(backend_python), "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env,
                        label="Alembic migration", timeout=120)
            if database_state(database) != "ready":
                raise StartError("Migration returned success but schema readiness still fails. Preserve the database and inspect Alembic history.")
            print("Alembic migration completed and schema verified.")
            log_event("Native migration completed and schema verified.")
        else:
            print("SQLite schema already matches the checked-out Alembic head.")
            log_event("Native SQLite schema matches the checked-out migration head.")
    backend: subprocess.Popen[bytes] | None = None
    frontend: subprocess.Popen[bytes] | None = None
    server: socket.socket | None = None
    token: str | None = None
    rotate_log(LOGS / "backend.log")
    rotate_log(LOGS / "frontend.log")
    with (LOGS / "backend.log").open("ab") as backend_log, (LOGS / "frontend.log").open("ab") as frontend_log:
        try:
            backend = subprocess.Popen([str(backend_python), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
                                        "--port", str(backend_port), "--no-access-log"], cwd=BACKEND, env=env,
                                       stdout=backend_log, stderr=subprocess.STDOUT,
                                       **process_group_options())
            wait_http(f"http://127.0.0.1:{backend_port}/health/ready", backend, "Backend")
            log_event(f"Native backend ready; PID {backend.pid}; port {backend_port}.")
            frontend = subprocess.Popen([npm, "run", "dev", "--", "--host", "127.0.0.1", "--port",
                                         str(frontend_port), "--strictPort"], cwd=FRONTEND, env=env,
                                        stdout=frontend_log, stderr=subprocess.STDOUT,
                                        **process_group_options())
            wait_http(f"http://127.0.0.1:{frontend_port}/", frontend, "Frontend")
            log_event(f"Native frontend ready; PID {frontend.pid}; port {frontend_port}.")
            if seed_demo:
                env["DEVCOLLAB_DEMO_API"] = f"http://127.0.0.1:{backend_port}/api/v1"
                run_checked([str(backend_python), str(ROOT / "scripts" / "seed_demo.py"),
                             "--api-url", env["DEVCOLLAB_DEMO_API"]], cwd=BACKEND, env=env,
                            label="Demo seed", timeout=120)
                print("Synthetic demo data is ready. No live provider or external repository was contacted.")
                log_event("Synthetic local demo seed completed.")
            server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server.bind(("127.0.0.1", 0))
            server.listen(2)
            token = secrets.token_urlsafe(32)
            write_state({"pid": os.getpid(), "control_port": server.getsockname()[1], "token": token,
                         "frontend_port": frontend_port, "backend_port": backend_port})
            print(f"Native development ready: http://127.0.0.1:{frontend_port}/")
            print(f"Backend readiness: http://127.0.0.1:{backend_port}/health/ready")
            print(f"Logs: {LOGS}. Press Ctrl+C to stop launcher-owned processes.")
            control_loop(server, token, backend, frontend)
        finally:
            if server:
                server.close()
            if token and read_state() and read_state().get("token") == token:
                STATE.unlink(missing_ok=True)
            if frontend:
                stop_process(frontend)
            if backend:
                stop_process(backend)
            log_event("Native launcher-owned services stopped.")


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
    log_event("Full infrastructure Compose startup requested; monitoring remains optional.")
    run_checked([*compose, "up", "--detach", "--build", "--wait", "--wait-timeout", "180"],
                cwd=ROOT, env=env, label="Compose startup", timeout=900)
    run_checked([*compose, "exec", "-T", "backend", "python", "-c",
                 "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/ready', timeout=3)"],
                cwd=ROOT, env=env, label="Backend readiness", timeout=12)
    wait_worker(compose, env)
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{web_port}/", timeout=5) as response:
            if response.status != 200:
                raise StartError("Compose frontend is running but did not return HTTP 200.")
    except (OSError, urllib.error.URLError) as exc:
        raise StartError("Compose frontend is unavailable. Inspect docker compose ps and logs.") from exc
    print(f"Full infrastructure ready: http://127.0.0.1:{web_port}/")
    log_event(f"Full infrastructure backend and frontend ready; web port {web_port}.")
    print("Use docker compose stop to stop only this project's services; named volumes are preserved.")


def wait_worker(compose: list[str], env: dict[str, str]) -> None:
    for attempt in range(3):
        try:
            run_checked([*compose, "exec", "-T", "worker", "celery", "-A", "app.intel:celery_app",
                         "inspect", "ping", "--timeout=3"], cwd=ROOT, env=env,
                        label="Worker readiness", timeout=20)
            return
        except StartError:
            if attempt == 2:
                raise StartError("Celery worker did not answer after three bounded checks. Inspect this project's worker and broker status.") from None
            time.sleep(2)


def docker_control(action: str) -> None:
    docker = shutil.which("docker")
    if not docker:
        raise StartError("Docker CLI is unavailable; cannot inspect this project's Compose services.")
    if action == "stop":
        run_checked([docker, "compose", "stop"], cwd=ROOT, env=dict(os.environ),
                    label="Compose stop", timeout=90)
        print("Stopped this project's Compose services; named volumes were preserved.")
        return
    try:
        result = subprocess.run([docker, "compose", "ps", "--format", "json"], cwd=ROOT,
                                capture_output=True, text=True, timeout=15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise StartError("Compose status is unavailable.") from exc
    if result.returncode:
        raise StartError("Compose status failed; check Docker Engine and private .env settings.")
    try:
        rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
        if len(rows) == 1 and isinstance(rows[0], list):
            rows = rows[0]
    except ValueError as exc:
        raise StartError("Compose status output could not be parsed.") from exc
    if not rows:
        print("This project's Compose services are stopped.")
    else:
        for row in rows:
            print(f"{row.get('Service', 'service')}: {row.get('State', 'unknown')} {row.get('Health', '')}".strip())


def main() -> int:
    parser = argparse.ArgumentParser(description="Start the existing DevCollab development stack.")
    parser.add_argument("--mode", choices=("native", "docker"), default="native")
    parser.add_argument("--action", choices=("start", "stop", "status", "restart"), default="start")
    parser.add_argument("--frontend-port", type=int)
    parser.add_argument("--backend-port", type=int, default=8000)
    parser.add_argument("--install", action="store_true", help="Install locked project dependencies explicitly")
    parser.add_argument("--seed-demo", action="store_true", help="Seed synthetic data in native development mode")
    parser.add_argument("--compose-override", type=Path, help="Optional local Compose overlay for build trust or ports")
    args = parser.parse_args()
    log_event(f"Launcher {args.action} requested in {args.mode} mode; PID {os.getpid()}.")
    try:
        if args.mode == "docker":
            if args.seed_demo:
                raise StartError("--seed-demo currently requires native development mode.")
            if args.action == "status":
                docker_control("status")
            elif args.action == "stop":
                docker_control("stop")
            else:
                if args.action == "restart":
                    docker_control("stop")
                docker_start(args.frontend_port or 8080, args.compose_override)
        else:
            if args.action == "status":
                native_control("status")
            elif args.action == "stop":
                native_control("stop")
            else:
                if args.action == "restart":
                    native_control("stop")
                    deadline = time.monotonic() + 12
                    while read_state() and time.monotonic() < deadline:
                        time.sleep(0.2)
                    if read_state():
                        raise StartError("Previous launcher did not stop within 12 seconds.")
                native_start(args.frontend_port or 5173, args.backend_port, args.install, args.seed_demo)
    except KeyboardInterrupt:
        print("Stopping launcher-owned services.")
        log_event("Launcher interrupted; owned services stopped.")
        return 0
    except StartError as exc:
        print(f"Startup failed: {exc}", file=sys.stderr)
        log_event(f"Launcher failed: {exc}")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
