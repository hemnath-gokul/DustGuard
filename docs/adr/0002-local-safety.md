# 0002 — A bounded watch-only release

The owner authorized local operation and later requested publication of the source on GitHub. External application hosting, paid resources and real funds remain outside this release.

* One account is one tenant. A wallet is an authorized watch record for one native SegWit P2WPKH public address. Registration never demonstrates authority to spend. Multiple tenants may watch the same script independently.
* Use isolated Bitcoin Core regtest with a private server-side RPC endpoint and no wallet. Read complete bounded chains and mempool snapshots. Refuse an incomplete snapshot. Store the relevant public outputs plus a cursor, rather than running a full address index. Signet and mainnet are excluded from this build. A separate deterministic demo environment has its own database and explicit labels.
* Permit only confirmed, mature, currently unspent outputs of a single watch for an unsigned PSBT. Use an explicit integer fee, return change to that watch with a reuse warning and reject uneconomic change. Recheck before returning. Never sign, broadcast or promise protection in another wallet.
* Use PostgreSQL row locks for serialization, opaque server sessions, and persisted notifications as a replayable event log. No Redis. SQLite is for isolated development and tests. Run one ingestion worker per database.
* Rules remain authoritative. Isolation Forest is exploratory until independently labeled data and review justify use. No untrusted serialized model files.
* Publish only reviewed, standardized indicators. Never expose evidence, author identifiers or wallet links on the public feed. Administrators have policy and redacted audit access, analysts handle moderation. No role inherits access to another account's watches.
* Generated OpenAPI schemas are authoritative for the routes. Operational targets are proposed in REQUIREMENTS. Missing evidence stays pending.
