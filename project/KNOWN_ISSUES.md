# Local release limits

* No trustworthy labeled real-world corpus was available. Rules are the active signal. Isolation Forest diagnostics describe synthetic data only.
* Monitoring is limited to lowercase P2WPKH addresses on isolated, unpruned regtest. Full replay on change is capped at 2,000 blocks and 500 pending transactions. No production availability or sustained ingestion-latency claim.
* A monitored address does not establish spending authority. Local quarantine cannot constrain other wallets. Existing unsigned drafts can become stale. Change reuse has privacy implications.
* A local operator must provision privileged accounts, manage backups and enforce offline retention. Use a separate hostname for the demo to prevent cookie collisions.
* Starlette warns that the HTTPX-backed test client integration is deprecated. Review a supported migration before the next framework upgrade.
* Selected automated accessibility checks passed. Full manual WCAG verification, external security review, live hosting and labeled-model validation remain open. See GitHub Actions for the CI status of each commit.
