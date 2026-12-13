# DustGuard

DustGuard monitors public P2WPKH addresses on an isolated Bitcoin Core regtest node. Review risk evidence, receive alerts, quarantine individual outputs, build an unsigned PSBT and submit reports for independent moderation.

**Local use only.** There are no private keys, signing services, transaction submission endpoints or mainnet connections. A watch is a private monitoring record. It gives no authority over funds. Quarantine applies only to plans created here. Treat test addresses as disposable.

## Run locally

Use Docker Desktop with Linux x86-64 containers and Python 3.12 or later. From the repository root run

```powershell
python infrastructure/bootstrap.py
docker compose build core api
docker compose up -d --no-build --wait
```

Open [DustGuard](http://127.0.0.1:8000) and create a local account using an email-shaped identifier and a unique password with at least 12 characters. Email delivery is disabled. PostgreSQL and Core are private to Compose. Only the API and compiled UI bind to loopback. The bootstrap command creates local credentials under the ignored .local directory and preserves existing values.

A new regtest chain starts empty. To try the workflow with local fixtures, see [Deployment and recovery](docs/DEPLOYMENT.md). For the separate [synthetic demonstration](http://localhost:8001), use the demo instructions there. The two workspaces have separate data stores. Use the exact host names shown to keep browser cookies separate.

1. Select **Add wallet** and enter an authorized public test address. The synthetic workspace prefills a fixture.
2. Open a receipt to see the score, evidence and confirmation status. Select **Quarantine output** to exclude it from plans. Release it from **Quarantine**.
3. Choose **Unsigned builder** to inspect eligible inputs, change and the PSBT. Review the explicit fee and change reuse warning. The app cannot send payments.
4. Submit supporting evidence under **Threat reports**. A different reviewer must approve publication. Never paste secrets or personal data.
5. Use **Settings** to find your local account number. An authorized machine operator can assign a role with `docker compose exec api python -m backend.manage role ACCOUNT_NUMBER analyst`. Roles are user, analyst and admin. Changing a role ends that account's sessions.

Use `docker compose stop` to pause the local stack. Keep its volumes and local secret files together.

## Development

```powershell
uv sync --frozen --python 3.12 --group ml
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
$env:DG_MODE='demo'
uv run --frozen python -m backend.manage init
uv run --frozen python -m backend.worker
```

In a second shell set the same DG_MODE and run `uv run --frozen uvicorn backend.main:app --host 127.0.0.1 --port 8010 --no-access-log`. SQLite is the development fallback. Set DATABASE_URL for a dedicated PostgreSQL database. No environment file is implicitly loaded by Python. Use one worker per database.

Read the [design](docs/DESIGN.md), [API contract](docs/API_CONTRACT.md), [test guide](docs/TESTING_STRATEGY.md), [security assessment](docs/THREAT_MODEL.md), [acceptance evidence](docs/ACCEPTANCE_CRITERIA.md) and [progress log](project/PROGRESS.md).
