"""Create or resume a synthetic demo workspace using the local development API."""

import argparse
import json
import os
import re
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit
from uuid import NAMESPACE_URL, uuid5

import httpx


def checked(response):
    if not response.is_success:
        raise RuntimeError(
            f"{response.request.method} {response.request.url.path} returned {response.status_code}"
        )
    return response.json() if response.status_code != 204 else None


def ensure(client, path, match, body):
    for row in checked(client.get(path)):
        if all(row.get(key) == value for key, value in match.items()):
            return row
    return checked(client.post(path, json=body))


def identity(client, email, password, name, mail_dir):
    fields = {"email": email, "password": password}
    response = client.post("/auth/login", json=fields)
    if response.status_code == 401:
        response = client.post("/auth/register", json={**fields, "name": name})
    session = checked(response)
    client.headers["Authorization"] = "Bearer " + session["access_token"]
    user = session["user"]
    if not user["verified"]:
        for item in sorted(
            mail_dir.glob("*.json"), key=lambda file: file.stat().st_mtime, reverse=True
        ):
            mail = json.loads(item.read_text())
            if mail["to"] == email and mail["purpose"] == "verify":
                checked(client.post("/auth/verify", json={"token": mail["token"]}))
                break
        else:
            raise RuntimeError(
                "Synthetic verification capture is missing. Enable the test-mail overlay."
            )
    return user


def key(namespace, purpose):
    return str(uuid5(NAMESPACE_URL, "devcollab:synthetic:" + namespace + ":" + purpose))


def seed(owner, teammate, guest, namespace, password, mail_dir):
    owner_user = identity(
        owner,
        f"demo-{namespace}-lead@example.org",
        password,
        "Morgan Vale (demo)",
        mail_dir,
    )
    teammate_user = identity(
        teammate,
        f"demo-{namespace}-dev@example.org",
        password,
        "Avery Lin (demo)",
        mail_dir,
    )
    guest_user = identity(
        guest,
        f"demo-{namespace}-guest@example.org",
        password,
        "Taylor Reed (public viewer demo)",
        mail_dir,
    ) if guest is not None else None
    title = f"Compass Engineering (synthetic {namespace})"
    workspace = ensure(owner, "/workspaces", {"name": title}, {"name": title})
    if workspace["role"] != "owner":
        raise RuntimeError("The synthetic account must own the demo workspace.")
    root = "/workspaces/" + workspace["id"]
    if not any(
        member["id"] == teammate_user["id"]
        for member in checked(owner.get(root + "/members"))
    ):
        invite = checked(
            owner.post(
                root + "/invitations",
                json={"email": teammate_user["email"], "role": "developer"},
            )
        )
        checked(teammate.post("/invitations/" + invite["id"] + "/accept"))
    if guest_user and not any(
        member["id"] == guest_user["id"]
        for member in checked(owner.get(root + "/members"))
    ):
        invite = checked(owner.post(root + "/invitations", json={
            "email": guest_user["email"], "role": "viewer",
        }))
        checked(guest.post("/invitations/" + invite["id"] + "/accept"))

    projects = root + "/projects"
    project = ensure(
        owner,
        projects,
        {"key": "CMP"},
        {
            "key": "CMP",
            "name": "Compass API",
            "description": "Synthetic fixture for release planning and review.",
        },
    )
    work = projects + "/" + project["id"]
    today = datetime.now(UTC).date()
    history = ensure(
        owner,
        work + "/sprints",
        {"name": "Ship the baseline"},
        {
            "name": "Ship the baseline",
            "goal": "Confirm route normalization",
            "start_date": (today - timedelta(days=21)).isoformat(),
            "end_date": (today - timedelta(days=8)).isoformat(),
        },
    )
    cycle = ensure(
        owner,
        work + "/sprints",
        {"name": "Harden the release"},
        {
            "name": "Harden the release",
            "goal": "Make release checks repeatable",
            "start_date": today.isoformat(),
            "end_date": (today + timedelta(days=7)).isoformat(),
        },
    )
    for title, status, assignment, sprint, points, priority in (
        ("Publish route normalization", "done", owner_user["id"], history, 3, "medium"),
        (
            "Add a readiness check",
            "in_progress",
            teammate_user["id"],
            cycle,
            5,
            "urgent",
        ),
        ("Document rollback steps", "todo", owner_user["id"], cycle, 2, "high"),
        ("Plan release observations", "backlog", teammate_user["id"], None, 3, "low"),
    ):
        ensure(
            owner,
            work + "/issues",
            {"title": title},
            {
                "title": title,
                "status": status,
                "assignee_id": assignment,
                "sprint_id": sprint["id"] if sprint else None,
                "estimate": points,
                "priority": priority,
            },
        )
    if history["status"] == "planned":
        history = checked(
            owner.patch(work + "/sprints/" + history["id"], json={"status": "active"})
        )
    if history["status"] == "active":
        checked(
            owner.patch(
                work + "/sprints/" + history["id"], json={"status": "completed"}
            )
        )
    if cycle["status"] == "planned":
        checked(
            owner.patch(work + "/sprints/" + cycle["id"], json={"status": "active"})
        )

    intel = root + "/intel"
    capabilities = checked(owner.get(intel + "/capabilities"))
    if capabilities["provider"] != "demo":
        raise RuntimeError("The API did not report its deterministic demo provider.")
    ensure(
        owner,
        intel + "/knowledge",
        {"title": "Compass rollout runbook"},
        {
            "title": "Compass rollout runbook",
            "project_id": project["id"],
            "body": "# Rollout\nDeploy the candidate to staging. Verify readiness and liveness before routing traffic. Roll back to the last healthy release if readiness fails.",
            "tags": ["synthetic", "release"],
        },
    )
    checked(
        owner.post(
            intel + "/reviews",
            json={
                "language": "python",
                "code": "try:\n    run_check()\nexcept:\n    pass",
                "submission_key": key(namespace, "review"),
            },
        )
    )
    github = root + "/github"
    repo = ensure(
        owner,
        github,
        {"slug": "example/compass", "mode": "fixture"},
        {
            "slug": "example/compass",
            "mode": "fixture",
        },
    )
    repo_path = github + "/" + repo["id"]
    job = checked(
        owner.post(
            repo_path + "/index-jobs",
            json={
                "branch": "main",
                "request_key": key(namespace, "index"),
            },
        )
    )
    for _ in range(30):
        if job["status"] not in {"queued", "running"}:
            break
        time.sleep(0.5)
        job = checked(owner.get(repo_path + "/index-jobs/latest"))
    if job["status"] != "succeeded":
        raise RuntimeError(
            f"Synthetic indexing is {job['status']}. Check the worker and retry in Repositories."
        )

    channel = ensure(
        owner,
        root + "/channels",
        {"name": "release-demo"},
        {
            "name": "release-demo",
            "project_id": project["id"],
        },
    )
    checked(
        owner.post(
            root + "/channels/" + channel["id"] + "/messages",
            json={
                "body": "Synthetic release check: review readiness before routing traffic.",
                "client_id": key(namespace, "message"),
                "mention_ids": [teammate_user["id"]],
            },
        )
    )
    checked(teammate.get(root + "/notifications"))
    checked(owner.get(root + "/analytics"))
    print(
        f"Synthetic workspace: {workspace['name']} · project CMP. Sign in with the demo lead or teammate identity."
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--namespace", default=os.getenv("DEVCOLLAB_DEMO_NAMESPACE", "portfolio")
    )
    parser.add_argument(
        "--api-url",
        default=os.getenv("DEVCOLLAB_DEMO_API", "http://127.0.0.1:8000/api/v1"),
    )
    parser.add_argument("--portfolio-guest", action="store_true",
                        help="Add a verified synthetic read-only viewer for portfolio mode")
    args = parser.parse_args()
    url = urlsplit(args.api_url)
    if (
        os.getenv("APP_ENV") not in {"development", "test"}
        or os.getenv("AI_PROVIDER", "demo") != "demo"
        or url.scheme != "http"
        or url.hostname not in {"localhost", "127.0.0.1", "::1"}
        or url.username
        or url.password
        or url.path != "/api/v1"
        or url.query
        or url.fragment
    ):
        raise SystemExit(
            "Use an explicitly configured local development/test API with AI_PROVIDER=demo."
        )
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,19}", args.namespace):
        raise SystemExit("Use a short lowercase synthetic namespace.")
    password = os.getenv("DEVCOLLAB_DEMO_PASSWORD", "")
    if len(password) < 12:
        raise SystemExit(
            "Set DEVCOLLAB_DEMO_PASSWORD to a development-only password of at least 12 characters."
        )
    capture = os.getenv("MAIL_CAPTURE_DIR")
    if not capture or not Path(capture).is_dir():
        raise SystemExit(
            "Enable the isolated synthetic mail capture and set MAIL_CAPTURE_DIR."
        )
    options = {"base_url": args.api_url, "timeout": 12, "trust_env": False}
    with httpx.Client(**options) as owner, httpx.Client(**options) as teammate:
        if args.portfolio_guest:
            with httpx.Client(**options) as guest:
                seed(owner, teammate, guest, args.namespace, password, Path(capture))
        else:
            seed(owner, teammate, None, args.namespace, password, Path(capture))


if __name__ == "__main__":
    main()
