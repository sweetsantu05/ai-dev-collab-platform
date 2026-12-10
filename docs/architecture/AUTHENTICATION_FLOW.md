# Authentication flow

`auth.py` uses Argon2 passwords, short-lived signed access JWTs and opaque rotating refresh tokens. The JWT identifies a database login session. A signed token alone does not authorize a revoked session. `api.ts` keeps access tokens in memory; refresh cookies are HttpOnly, and cookie endpoints require the configured Origin.

```mermaid
sequenceDiagram
  participant Browser
  participant API
  participant DB
  Browser->>API: password login
  API->>DB: verify password; persist session and refresh hash
  API-->>Browser: access JWT + HttpOnly cookie
  Browser->>API: bearer API request
  API->>DB: live session + membership checks
  Browser->>API: refresh cookie + Origin
  API->>DB: lock session; claim unused refresh; rotate hash
  API-->>Browser: new access JWT + cookie
```

`refresh` locks the session and uses a conditional `used=False` update. A reused refresh revokes the session. Frontend refresh requests are coordinated to avoid accidental replay from concurrent browser requests. Password replacement revokes sessions; current-session revoke routes the UI back to login. JWT configuration must be shared across API workers; the random development fallback is intentionally ephemeral and unsuitable for production.

Forgot-password responses are generic to avoid account enumeration. Challenges are expiring, hashed and purpose-specific. Local capture writes private development/test files, not public API tokens. Real mail delivery is an outstanding production integration; do not advertise successful email delivery. Invitation acceptance requires verified matching email. Workspace roles are separate from authentication and must be checked after identity is established.
