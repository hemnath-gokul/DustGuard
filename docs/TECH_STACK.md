# Verified local stack

* Python 3.12 with FastAPI, Uvicorn, SQLAlchemy, Alembic, psycopg, Argon2, HTTPX and embit. Python constraints and the frozen resolution are in pyproject.toml and uv.lock.
* PostgreSQL 17 in Docker Compose and SQLite for isolated native runs. A single ingestion worker uses the same application package. Redis is deferred.
* Bitcoin Core 32.1 regtest only. The official Linux x86-64 archive and the locally tested Windows zip are checked against SHA-256 digests. No third-party provider is needed.
* Node 24, React, TypeScript, Vite, Tailwind CSS, TanStack Query, Lucide and locally bundled Inter and IBM Plex Mono fonts. Use frontend/package-lock.json with npm ci.
* scikit-learn and NetworkX live in the optional ml dependency group. No model binary or unverified dataset is loaded in the server.
* pytest, Ruff, mypy, Playwright, axe, pip-audit and Gitleaks. The CI workflow is in .github/workflows/check.yml.

Compose image digests are fixed. Runtime and frontend dependency audits are part of the test procedure. Keep upstream license notices when distributing assets. A full legal or license review for redistribution has not been performed.
