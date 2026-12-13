# DustGuard progress — 2026-12-13

Phase 13 local review finished. The release boundary is a private regtest monitor plus a distinct synthetic demo. The owner subsequently requested an initial source push to [hemnath-gokul/DustGuard](https://github.com/hemnath-gokul/DustGuard). Application hosting remains local.

## Delivered

* Requirements, local architecture, ERD, workflows, threat assessment and acceptance traceability in docs and docs/adr.
* FastAPI, SQLAlchemy, Alembic, session rotation, owner-scoped REST and SSE, Bitcoin Core adapter, worker, rules, quarantine, PSBT and moderation in backend.
* React and TypeScript UI in frontend, offline Isolation Forest evaluation in ml, integration suites in tests and frontend/e2e.
* Frozen dependencies, Docker Compose, fixture helper, local operations guide and a GitHub Actions definition. Check the [workflow runs](https://github.com/hemnath-gokul/DustGuard/actions/workflows/check.yml) for remote results.

## Observed checks

| Command or procedure | Final result |
| --- | --- |
| git status --short --branch, git ls-files, skill metadata and session catalog comparison | Initial main had no commits, 60 staged files and two untracked root files. All 12 local skills were discoverable. Preserved the index. |
| uv sync --python 3.12 --group ml and uv lock --check | Environment installed, frozen resolution checked. |
| python -m backend.manage init, alembic current, alembic check | Revision 0001 applied. No pending metadata changes on SQLite or PostgreSQL. |
| python -m pytest -q tests/test_chain.py tests/test_regressions.py | 7 passed, including the isolated Core HTTP/SSE case. |
| python -m pytest -q tests/test_limits.py tests/test_api.py | 13 passed. |
| python -m pytest -q with DG_BITCOIND on temporary SQLite | 20 passed, 0 skipped, 1 test-client deprecation warning. |
| Same command with DG_TEST_DATABASE on isolated PostgreSQL 17 | 20 passed, 0 skipped, same warning. |
| ruff check backend tests ml infrastructure, ruff format --check backend tests ml infrastructure, mypy backend ml | Passed. 29 files formatted, 15 source files type checked. |
| npm.cmd run build, npx.cmd prettier --check src e2e and npm.cmd test in frontend | TypeScript and Vite build passed. Formatting passed. 3 Chromium tests passed including responsive UI, negative states and selected axe checks. |
| uv export --frozen --no-dev --no-emit-project --no-hashes and pip-audit --no-deps --disable-pip -r .local/prod.txt | No known vulnerabilities reported in the exported runtime requirements. The auditor cautioned about the unhashed audit input. |
| npm.cmd audit --audit-level=moderate | 0 known vulnerabilities reported. |
| Gitleaks v8.24.3 dir --redact --no-banner on mounted backend, tests, ML, frontend source and E2E, infrastructure, Compose and workflow files | No leaks detected in scanned paths. |
| python -m ml.evaluate | Repeated synthetic/v1 output. Training 360 records from 90 groups, held out 120 from 30 later groups. Rules flagged 1, anomaly detector 7, joint flags 1. No real labels or accuracy estimates. |
| python -m tests.benchmark | Synthetic local PostgreSQL dataset of 100 accounts, 1,000 watches and 100,000 receipts. 25 concurrent sessions and 225 measured ASGI reads. Final p95 219.01 ms including overview 233.99 ms, receipts 200.71 ms and watch lists 190.33 ms. |
| python infrastructure/bootstrap.py, docker compose config -q, docker compose build core api, docker compose up -d --no-build --wait | Local stack healthy. Separate dustguard-demo project also healthy. Both migrations exited 0. |
| python infrastructure/regtest_fixture.py, bitcoin-cli getblockcount and getconnectioncount on isolated Core | Height 101, zero peers. Only locally generated coinbase fixtures. |
| pg_dump -Fc, createdb and pg_restore --exit-on-error on a disposable PostgreSQL container | Full custom dump restored into a separate DB. Verified synthetic marker, revision 0001 and all 10 public tables. Disposable test container stopped. |
| HTTP GET /, /api/v1/health, /api/v1/ready and /openapi.json | Both loopback services returned 200 landing pages, expected mode, ready true and the watch-detail contract. |
| git diff --check and git diff --cached --check | Passed with Windows line-ending notices. |
| Pre-publication check with git ls-remote, git checkout-index and Gitleaks | Target initially empty. Scanned 111 staged files, with no secrets detected. Kept local credentials, databases, generated assets and two unrelated untracked files out of the snapshot. |

## Corrections and remaining limits

Early checks exposed two bodyless DELETE failures, lint findings, a SQL placeholder error in the benchmark and a schema conflict in the initial schema-only restore. Corrected the length guard and benchmark, formatted and fixed lint findings, and verified a full backup restore. Initial read p95 values were 756.85 ms during a container build and 580.82 ms on repeat. Combined the session and user lookup and reused a bounded PostgreSQL connection pool before the final measurement.

Local endpoints are [regtest](http://127.0.0.1:8000) and [demo](http://localhost:8001). Follow README.md for startup and docs/DEPLOYMENT.md for recovery. Remaining release limitations are tracked in KNOWN_ISSUES.md and docs/ACCEPTANCE_CRITERIA.md. No public production readiness claim.
