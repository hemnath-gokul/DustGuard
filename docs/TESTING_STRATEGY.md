# Verification procedure

Use isolated test accounts and synthetic scripts. Never use public wallets, secrets or live funds. All tests assume execution at the repository root except the frontend commands.

## Backend and model

```powershell
uv sync --frozen --python 3.12 --group ml
$env:DG_BITCOIND=(Resolve-Path '.local/bitcoin-32.1/bin/bitcoind.exe').Path
uv run --frozen pytest -q tests/test_chain.py tests/test_regressions.py
uv run --frozen pytest -q
uv run --frozen ruff check backend tests ml infrastructure
uv run --frozen ruff format --check backend tests ml infrastructure
uv run --frozen mypy backend ml
uv run --frozen --group ml python -m ml.evaluate
```

Use the location of a verified Bitcoin Core executable on the machine or keep bitcoind on PATH. The Windows archive used for the local test was bitcoin-32.1-win64.zip with SHA-256 b5b0c2cd007d69e96880907c79f9ae19ae82728f95fc8c923b4a07dab795b45d. The live provider case skips if the executable is missing. A skip cannot satisfy AC2. The test starts a wallet-disabled, disconnected node with a temporary data directory, uses coinbase-only fixtures, checks SSE resumption and reorganization, and stops the node.

Without DG_TEST_DATABASE the suite uses temporary SQLite files. To repeat against PostgreSQL, set DG_TEST_DATABASE to a dedicated loopback SQLAlchemy psycopg URL ending in /dustguard_test. The database role needs create-schema privileges. Tests use random, disposable schemas. Never point this setting at the application database. Run the full suite again, then run `uv run --frozen python -m tests.benchmark`. The benchmark uses an in-process ASGI client, synthetic database rows, 25 sessions, three warm-up reads each and nine measured reads per session. It is not a browser, streaming or network latency test.

## UI

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd test
npx.cmd prettier --check src e2e
npm.cmd audit --audit-level=moderate
Set-Location ..
```

Playwright starts a temporary demo process and database on 127.0.0.1 port 18763. It checks signup, watch creation, quarantine across reloads, release, unsigned PSBT creation, notifications, report submission, removal and logout. Mobile coverage includes navigation, invalid inputs, keyboard handling and horizontal overflow. Axe checks selected views. Manually test assistive technology, zoom and all role-specific workflows before claiming WCAG conformance.

## Security and operations

Follow the CI file for frozen runtime dependency auditing, redacted secret scanning and Compose smoke tests. Verify health, readiness, migrations and zero peers. Test restoration on a separate database using a synthetic marker, never by overwriting the original database. Record actual failures and rerun affected checks after corrections. See project/PROGRESS.md for the local evidence.
