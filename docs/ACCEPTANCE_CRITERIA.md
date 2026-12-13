# Acceptance evidence — local release

Reviewed 2026-12-13. Scope is the isolated regtest and synthetic profiles described in ADR 0002. A synthetic example never substitutes for actual node evidence. Full commands and limitations are in project/PROGRESS.md.

| Criterion | Local evidence | Disposition |
| --- | --- | --- |
| AC1 Authentication and cross-tenant denial | tests/test_api.py and tests/test_limits.py exercise token reuse, expiry, CSRF, object authorization, ownership, throttling and deletion. | Passed locally |
| AC2 Test network monitoring | test_bitcoin_core starts Bitcoin Core 32.1 with a fresh, disconnected node, watches a synthetic script and checks the actual 5,000,000,000 sat coinbase receipt. | Passed on regtest |
| AC3 Idempotency and chain recovery | Duplicate sync leaves one alert. The live case invalidates and reconsiders a block. Replacement and spend handling also use isolated fixtures. | Passed locally |
| AC4 Explainable detection | Versioned evidence and low-value controls tested. A reproducible offline Isolation Forest run used unlabeled, synthetic held-out groups. | Rule baseline passed. No labeled accuracy evidence |
| AC5 Authenticated live alerts | Real HTTP SSE stream resumed from Last-Event-ID and received an actual regtest invalidation event. Account and revoked-session denial tested. | Passed locally |
| AC6 Persistent exclusions | Shared-address tenant separation, parallel quarantine, release, reappearance and page reload tested. | Passed locally |
| AC7 Unsigned construction | Decoded PSBT input and fee checks, quarantine exclusion, stale and spent-input rejection, regtest maturity and no partial signatures. | Passed locally |
| AC8 Moderation | Regular user denial, independent review, restricted public projection and withdrawal tested. | Passed locally |
| AC9 Analytics and accessibility | Persisted aggregates and desktop/mobile Chromium workflows passed. Axe checked three views and keyboard tests covered focus and dialog dismissal. | Partial. Manual WCAG verification remains |
| AC10 Local startup and security tests | Pinned Compose images built. Migrations reached revision 0001. Both modes reported ready. Tests and source/dependency scans passed within described scope. | Passed locally |
| AC11 Privacy throughout lifecycle | Restricted API projections, cross-account checks, watch deletion, alert expiry and redacted errors tested. | Partial. Offline backup lifecycle remains operational |
| AC12 Provider loss and recovery | Offline provider, stale checkpoint, 600-second simulated gap, automatic resync and readiness changes tested. | Passed in isolated scenarios |
| AC13 Detection fallback | The runtime has no dependency on learned artifacts. Rule scoring remains available without the optional ML group. | Passed for rules-only runtime |
| AC14 Non-custodial operation | Read-only application RPC method allowlist, wallet-disabled node, strict schema, unsigned builder and reviewed fixture setup. | Passed for local scope |
| AC15 Performance and accessibility | Local synthetic PostgreSQL workload p95 of 219.01 ms. Sustained provider and alert percentiles, hosted availability and complete WCAG review are outstanding. | Partial |

**Release recommendation** — suitable for local engineering and demonstration on isolated test data. Do not launch publicly or use with real funds. See project/KNOWN_ISSUES.md for open work.
