# HTTP contract

The compiled UI and API share an origin. JSON endpoints use /api/v1. The running API exposes generated request and response schemas at [/openapi.json](http://127.0.0.1:8000/openapi.json). Source models are in backend/api.py, backend/auth.py and backend/views.py. Unknown body properties are rejected. UTC times use Unix seconds. Satoshi amounts are JSON integers.

| Methods and paths | Access and semantics |
| --- | --- |
| GET health, ready | Public. Liveness returns mode and demo-only example addresses. Readiness requires a fresh worker snapshot. |
| POST auth/register, auth/login | JSON email and password. Password length 12–128. Returns account and sets opaque cookies. Registration assigns user only. |
| GET auth/me, POST auth/refresh, POST auth/logout | Account projection, single-use refresh and session family revocation. |
| GET wallets, POST wallets, GET and DELETE wallets/{wallet} | List, add, inspect or cascade-delete a private watch. Duplicate registration in one account returns 409. |
| GET wallets/{wallet}/transactions, wallets/{wallet}/utxos | Receipt-level rows, newest first. UTXOs omit spent and orphaned rows. An unsynchronized watch returns an empty list. |
| GET transactions/{txid}/detection | Evidence for watched outputs only. |
| GET quarantine, POST quarantine, POST quarantine/{id}/release | List active exclusions, exclude by wallet and output key, or release. Repeating the same state transition preserves state. |
| POST transactions/unsigned | wallet, destination, amount and fee. Returns selected outpoints, change and an unsigned base64 PSBT. |
| GET analytics/overview, notifications, events | Private aggregates, persisted alerts and server-sent events. |
| GET threats | Public transaction IDs and review times only. |
| GET and POST threat-reports | Users access their submissions. Reviewers access moderation records. One submission per user and transaction. |
| PATCH admin/threat-reports/{id} | Independent analyst or admin can publish or reject a pending report, or withdraw a published one. |
| GET admin/audit, PATCH admin/policy | Admin-only redacted history and review threshold from 30 to 100. |

Authenticated mutations require X-CSRF-Token matching the dg_csrf cookie. Browser origins must match. Send cookies on the same origin. Access expires after 15 minutes. Refresh expires after seven days with no sliding extension. Reusing a rotated token revokes the family. Never put credentials in URLs.

Paged lists support limit 1–200 and offset starting at zero. Wallets are capped at 50. Notifications use after as the exclusive lower bound and return newest first. SSE sends ascending event IDs after Last-Event-ID, checks session validity at each poll and emits keepalives. Reconnect clients deduplicate by ID. The UI refetches persisted state. Events age out after 30 days.

Errors return a detail field. Codes include 401 expired session, 403 role or CSRF denial, 404 inaccessible object, 409 state conflict, 413 request length, 415 invalid content type, 422 invalid data, 429 throttled and 503 unavailable provider. Never retry a failed create blindly. Refresh the relevant collection on conflict.
