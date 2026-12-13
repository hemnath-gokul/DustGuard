# Local operations

The Compose application uses a non-root API and worker, a separate migration job, a PostgreSQL volume and a wallet-disabled Core node with peer networking disabled. Base images and the Linux x64 Bitcoin Core archive are digest pinned. The API and worker share a read-only cookie mount. Core has no published ports. The application database role has schema creation privileges for Alembic and no cluster administration rights. The PostgreSQL bootstrap runs only on a new data volume.

Run the three startup commands in the README. Verify with `docker compose ps -a`, `docker compose exec api alembic current` and `curl.exe -f http://127.0.0.1:8000/api/v1/ready`. A successful migration exits with code 0. An unavailable worker or stale provider changes readiness to 503. The API still serves last-known data with warnings.

## Separate demo

From PowerShell at the root after building the main images

```powershell
$env:DG_MODE='demo'
$env:DG_PORT='8001'
docker compose -p dustguard-demo up -d --no-build --wait
Remove-Item Env:DG_MODE,Env:DG_PORT
```

Use [localhost:8001](http://localhost:8001). Synthetic amounts and alerts are clearly labeled. The separate project has isolated volumes. Its demo adapter makes no Core requests. To stop it, run `docker compose -p dustguard-demo stop`. A checkpoint rejects mode changes against an initialized database. Avoid changing network modes on existing volumes.

## Isolated regtest fixtures

The integration test starts its own temporary process with networking and wallets disabled. For interactive use the local Compose chain can also contain a coinbase fixture created on the isolated node. These are public hash-only scripts without spending keys. No third-party wallets are involved.

```text
Watch    bcrt1qh36pxul4vkr0yp2nk9cwnyp0ye4fwrtcaq9aqp
Target   bcrt1qcyu3cgf4z7gyyk2mgwdq6lrzauz42fgsmm3uwn
```

Print them with `docker compose exec api python -m backend.manage fixtures`. Use `python infrastructure/regtest_fixture.py` only against the empty local Compose node. The helper confirms regtest, zero peers, an empty chain and an empty mempool. It produces a single coinbase receipt to the first script and 100 blocks to the second, so the first receipt can be used to inspect an unsigned plan. No transaction is submitted. Wait for height 101. A newly initialized chain with no fixture has no receipts.

## Recovery

Protect the local credentials and all Docker volumes with OS permissions and disk encryption. Never attach them to reports. Snapshot the database before schema changes. For a local backup run `docker compose exec -T db pg_dump -U postgres -Fc -d dustguard -f /tmp/dg.dump` then `docker compose cp db:/tmp/dg.dump .local/dg.dump`. Encrypt offline backups and restrict access. Retain backups at most 30 days. Expiry of backup files is an operator responsibility.

Restore into a new empty database with the application role already provisioned. Use `pg_restore --exit-on-error` on a full custom-format dump. Verify revision, counts, network, watch access and quarantines before switching. Invalidate restored login sessions, run the migration job and reconcile with the original isolated chain. Do not use the baseline downgrade on valued data. It drops the tables.

## Release boundary

No public deployment. Before staging, assign an operator, restrict hosts and trusted origins, terminate TLS, require secure cookies, use an independent secret manager, separate the migration role, test streaming through the proxy and enforce distributed throttling. Validate backup encryption, monitoring, incident response and prolonged provider failures. Benchmark again on the target hardware. The local development profile is unsuitable for public exposure.
