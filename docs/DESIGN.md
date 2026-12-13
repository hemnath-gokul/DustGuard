# Local design

The API authenticates requests, runs authorization and privacy services, and serves the compiled React UI. A separate process reads a private Core endpoint. Both use PostgreSQL. SQLite is a single-machine development option. Every amount is an integer number of satoshis. Times are UTC.

```mermaid
erDiagram
  USER ||--o{ SESSION : authenticates
  USER ||--o{ WALLET : watches
  WALLET ||--o{ QUARANTINE : excludes
  OUTPUT ||--o{ QUARANTINE : referenced
  WALLET ||--o{ ALERT : receives
  OUTPUT ||--o{ ALERT : describes
  USER ||--o{ REPORT : submits
  USER ||--o{ AUDIT : acts
  CHECKPOINT ||--o{ OUTPUT : reconciles
```
Outputs contain network, transaction id, index, script address, amount, block, spend state and versioned detection evidence. Reports carry moderation state. The public indicator is a restricted projection. A wallet deletion cascades to its alerts and exclusions. Auditing uses opaque IDs.

```mermaid
sequenceDiagram
  participant Worker
  participant Core
  participant DB
  participant Browser
  participant API
  Worker->>Core: Check regtest identity, tip, blocks and mempool
  Worker->>Core: Verify stable tip and mempool
  Worker->>DB: Commit outputs, corrections, alerts and checkpoint atomically
  Browser->>API: Authenticated stream with last event ID
  API->>DB: Check session and read tenant alerts after cursor
  API-->>Browser: Event IDs and keepalives
```

```mermaid
sequenceDiagram
  participant Browser
  participant API
  participant DB
  participant Core
  Browser->>API: Request unsigned plan
  API->>DB: Lock owned watch, check freshness and exclude quarantined inputs
  API->>Core: Verify selected outpoints
  API-->>Browser: Unsigned PSBT, fees and change
```

Failure to verify a provider snapshot leaves the previous state readable with stale status. Builders fail closed. Delivery is at least once with event ID deduplication. A public address is never used as authorization.
