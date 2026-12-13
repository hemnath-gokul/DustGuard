# Relational contract

The initial migration is backend/migrations/versions/0001_baseline.py. The [ER diagram](DESIGN.md) shows relationships. See backend/db.py for executable constraints and indexes. PostgreSQL is used in Compose. SQLite with foreign keys enabled supports development.

* users holds unique normalized email, Argon2id verifier and constrained role. sessions contains only digests of credentials plus family, expiry and revocation state.
* wallets stores the private user association. The unique pair is user and address. The same address can appear in independent accounts.
* outputs stores relevant public chain facts. Uniqueness is network, transaction ID and output index. State and block data capture spend and reorg transitions. The key is network:txid:vout. Versioned risk and features are embedded JSON. Amounts use BIGINT in satoshis.
* quarantines is unique by wallet and output key. Active state survives reorgs. Audit records preserve transitions. alerts is a durable event log indexed on wallet and event ID. Deleting a watch cascades its alerts and exclusions.
* reports stores submitted evidence and moderation status. Published indicators are a restricted projection. audit records actions, numeric resources and operator or actor IDs. Neither stores login credentials.
* checkpoint stores mode, tip, height, freshness, fingerprint and review threshold for one deployment. The single worker atomically reconciles outputs, alerts and checkpoint. An incomplete capture never overwrites the last good snapshot.

Use python -m backend.manage init for Alembic upgrade plus mode initialization. Run alembic check after changes. The baseline downgrade drops all tables. Restore a verified backup to recover valued state. A mode mismatch requires a separate database. Ingesting the full chain, storing all raw inputs and operating a public address index are outside this release.
