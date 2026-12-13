# Security and privacy boundary

Run on loopback only. Require TLS, secure cookie configuration, trusted host and origin restrictions and a new security review before any hosted use. Do not expose PostgreSQL or Bitcoin Core RPC. Never collect spending credentials, forward user-supplied provider URLs, sign transactions or broadcast them.

Authenticate using Argon2id and opaque rotating server sessions. Require a per-session request token on authenticated mutations. Reject cross-origin writes. Rate limits apply per process and client address. The UI does not store authentication tokens in local storage. Cookie and SSE details are in API_CONTRACT.md.

A user may read and change only their own watches, exclusions, draft inputs, private alerts and submissions. Analysts and admins can independently review submitted evidence. A reviewer cannot moderate their own report. Admins can set the threshold and inspect redacted audit metadata. Neither role can inspect another user's watchlist. Privileged roles are granted from the local operator CLI.

Remove watches to delete their private wallet records, alerts and exclusions. Unwatched public outputs are pruned on successful reconciliation. Successful worker cycles also purge expired sessions, alerts over 30 days old, audit events over 90 days old and withdrawn or rejected reports after 30 days. Pending and published evidence remains until moderation resolves or withdraws it. Account removal and backup expiry require the local operator. Never share local volume snapshots or .local contents. Keep sensitive information out of free text.

See THREAT_MODEL.md for residual risks and DEPLOYMENT.md for backup handling.
