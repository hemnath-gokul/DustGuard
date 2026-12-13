# Architecture

DustGuard is a modular monolith with an independent ingestion process. The compiled React app and REST/SSE API share an origin. The browser never connects to Bitcoin Core. PostgreSQL holds durable state. One worker reconciles the bounded chain every five seconds and retries failures after ten. The API reads snapshots, performs authorization, serializes local selection changes and verifies selected inputs with Core. No Redis service is required.

See [the ERD and sequence diagrams](DESIGN.md), [database constraints](DATABASE_SCHEMA.md), [security boundaries](THREAT_MODEL.md) and [the local decision](adr/0002-local-safety.md).

| Boundary | Source |
| --- | --- |
| Origin, host, size, error and cache controls | backend/main.py |
| Account and session lifecycle | backend/auth.py |
| Object authorization, moderation, analytics and alerts | backend/api.py and backend/views.py |
| RPC, snapshot decoding and PSBT serialization | backend/bitcoin.py |
| Reconciliation and retries | backend/worker.py |
| Rule evidence and offline anomaly evaluation | backend/detection.py and ml/evaluate.py |
| Input eligibility and locking | backend/privacy.py |
| Schema, migrations and operator functions | backend/db.py, backend/migrations and backend/manage.py |
| Public UI, private workspace and session client | frontend/src |
| Deployment and local fixtures | compose.yaml and infrastructure |

The checkpoint fingerprint covers chain tip, pending transactions, watch set, published indicators, threshold and rules version. An unchanged snapshot skips rescanning unless a watch still needs synchronization. A changed chain triggers a stable snapshot replay within the explicit limits. Only relevant receipts, their state and versioned evidence are persisted. Durable alert rows commit with the checkpoint. Events can be replayed. An interrupted transaction leaves the prior snapshot intact.

Concurrent quarantine and plan requests lock the same wallet row. SQLite uses immediate write transactions. The builder chooses larger eligible outputs first, checks at most 100 candidates and refuses insufficient or uneconomic change. A draft cannot guarantee availability after construction. Public network synchronization would require a different indexing and recovery strategy.
