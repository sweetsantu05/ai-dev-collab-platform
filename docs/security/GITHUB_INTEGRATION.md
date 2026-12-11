# GitHub integration boundaries

Public browsing and synthetic fixtures work without credentials. Configured access requires GITHUB_INTEGRATION_TOKEN and a comma-separated GITHUB_ALLOWED_REPOSITORIES list. Use a fine-grained token with read-only contents/metadata/pull-request permissions limited to those repositories. Configure it securely in deployment environment settings or an ignored local .env. The application does not reuse the platform GH_TOKEN/Git authentication.

Only workspace owners/admins can connect configured repositories. Once explicitly connected, workspace members can read that shared repository within their existing role permissions. Server-side destination selection is fixed to api.github.com, redirects are disabled and source blobs use validated immutable SHAs. Source code is never executed. The allowlist is checked before a configured connection is created and the token is attached only for allowlisted slugs.

GITHUB_WEBHOOK_SECRET must contain at least 32 characters. Configure GitHub's webhook URL to /api/v1/workspaces/{workspace_id}/github/webhooks/{connection_id} and use that same secret through secure settings. HMAC-SHA256 validates the raw bounded body before parsing. The repository full_name must match the connection. Delivery IDs and hashes are retained with unique constraints; repeated payloads and IDs cannot apply the sync-required effect twice. Raw payloads and source code are not stored in the delivery table.

The receiver marks sync_required rather than pretending synchronization already happened. The Sync action performs the read-only refresh and clears that marker. Unknown event types are acknowledged without an effect. Fixture connections cannot receive real webhook events.

OAuth client authorization flow is not implemented in this build. Configured server-managed read access is the available credential mechanism. Live private access, permission expiry and real GitHub webhook delivery remain unverified; tests use synthetic signed payloads and mocked GitHub responses. Never interpret fixture tests as evidence of live GitHub authorization.

Interview exercise: why sign raw bytes before JSON decoding? Equivalent JSON documents can have different byte encodings. Another exercise: replay one payload with a new delivery UUID and verify that its connection-scoped digest still prevents duplicate effects.
