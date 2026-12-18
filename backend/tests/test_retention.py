from sqlalchemy import func, select

from app.assistant import AssistantRequest
from app.auth import Challenge, Invitation, LoginSession, RateBucket, RefreshToken
from app.retention import SESSION_GRACE_SECONDS, clean_batch
from app.tools import ToolPreview
from app.work_models import Issue, Project

NOW = 1_600_000_000


def test_bounded_expiry_preserves_active_replay_and_confirmed_tools(
    alice, workspace_id, session_factory
):
    user = alice["user"]["id"]
    with session_factory.begin() as db:
        project = Project(
            workspace_id=workspace_id, owner_id=user, key="RET", name="Retention"
        )
        db.add(project)
        db.flush()
        issue = Issue(
            project_id=project.id,
            reporter_id=user,
            identifier="RET-1",
            title="Keep",
            description="",
            status="todo",
            priority="medium",
            type="task",
            labels=[],
            position=1024,
        )
        db.add(issue)
        db.flush()
        db.add_all(
            [
                LoginSession(
                    id="expired", user_id=user, expires=NOW - SESSION_GRACE_SECONDS
                ),
                LoginSession(id="revoked", user_id=user, expires=NOW + 1, revoked=True),
            ]
        )
        db.flush()
        db.add_all(
            [
                RefreshToken(token_hash="expired-one", session_id="expired", used=True),
                RefreshToken(
                    token_hash="expired-two", session_id="expired", used=False
                ),
                RefreshToken(
                    token_hash="replay-marker", session_id="revoked", used=True
                ),
                Challenge(
                    token_hash="at-cutoff", user_id=user, purpose="verify", expires=NOW
                ),
                Challenge(
                    token_hash="live", user_id=user, purpose="verify", expires=NOW + 1
                ),
                Invitation(
                    id="old",
                    workspace_id=workspace_id,
                    email="old@example.org",
                    role="viewer",
                    expires=NOW,
                ),
                Invitation(
                    id="new",
                    workspace_id=workspace_id,
                    email="new@example.org",
                    role="viewer",
                    expires=NOW + 1,
                ),
                ToolPreview(
                    id="unconfirmed",
                    workspace_id=workspace_id,
                    user_id=user,
                    project_id=project.id,
                    payload={},
                    expires=NOW,
                ),
                ToolPreview(
                    id="confirmed",
                    workspace_id=workspace_id,
                    user_id=user,
                    project_id=project.id,
                    payload={},
                    issue_id=issue.id,
                    expires=NOW,
                ),
                RateBucket(key="old", window=NOW // 300 - 2, attempts=1),
                RateBucket(key="recent", window=NOW // 300 - 1, attempts=1),
            ]
        )
    with session_factory.begin() as db:
        result = clean_batch(db, timestamp=NOW, assistant_days=0, batch_size=1)
        assert result == {
            "challenges": 1,
            "invitations": 1,
            "previews": 1,
            "rate_buckets": 1,
            "refresh_tokens": 1,
            "sessions": 0,
            "assistant_requests_redacted": 0,
        }
    with session_factory.begin() as db:
        result = clean_batch(db, timestamp=NOW, assistant_days=0, batch_size=1)
        assert result["refresh_tokens"] == result["sessions"] == 1
        assert db.get(RefreshToken, "replay-marker").used
        assert db.get(LoginSession, "revoked").revoked
        assert db.get(ToolPreview, "confirmed").issue_id
        assert db.get(Challenge, "live") and db.get(Invitation, "new")
        assert db.get(RateBucket, ("recent", NOW // 300 - 1))
        assert not any(
            clean_batch(db, timestamp=NOW, assistant_days=0, batch_size=1).values()
        )


def test_opt_in_redacts_terminal_requests_and_keeps_their_identity(
    alice, workspace_id, session_factory
):
    common = {
        "workspace_id": workspace_id,
        "user_id": alice["user"]["id"],
        "fingerprint": "fixture-hash",
        "payload": {"question": "sensitive fixture"},
        "partial": "partial",
        "attempt": 3,
    }
    with session_factory.begin() as db:
        for name, status, age in [
            ("old-failed", "failed", 86400),
            ("old-running", "running", 90000),
            ("recent-done", "completed", 86399),
            ("old-queued", "queued", 120000),
        ]:
            db.add(
                AssistantRequest(
                    id=name,
                    submission_key=name,
                    status=status,
                    updated=NOW - age,
                    **common,
                )
            )
    with session_factory.begin() as db:
        assert (
            clean_batch(db, timestamp=NOW, assistant_days=0)[
                "assistant_requests_redacted"
            ]
            == 0
        )
        assert (
            clean_batch(db, timestamp=NOW, assistant_days=1)[
                "assistant_requests_redacted"
            ]
            == 1
        )
        old = db.get(AssistantRequest, "old-failed")
        assert old.payload == {} and old.partial == "" and old.attempt == 4
        assert old.fingerprint == "fixture-hash" and old.submission_key == "old-failed"
        for key in ("old-running", "old-queued", "recent-done"):
            assert db.get(AssistantRequest, key).payload
        assert db.scalar(select(func.count()).select_from(AssistantRequest)) == 4
        assert (
            clean_batch(db, timestamp=NOW, assistant_days=1)[
                "assistant_requests_redacted"
            ]
            == 0
        )
