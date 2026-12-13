# Local release requirements

A guest learns how small receipts can affect privacy. A wallet user watches authorized test addresses, reviews evidence, manages exclusions, receives alerts and submits reports. An analyst independently moderates submissions. An admin also sets review policy and inspects audit records. A local operator provisions privileged roles and manages recovery.

## Functional requirements

* FR1 — Use authenticated accounts and enforce resource ownership server-side. Every account is a separate tenant. Role changes revoke sessions.
* FR2 — Register up to 50 watches per account, each with a label and one network-valid regtest P2WPKH public address. Registration proves no spending rights.
* FR3 — Synchronize the bounded regtest history and mempool. Reconcile confirmations, spends, replacements, disconnected blocks and outages. Never silently truncate a snapshot.
* FR4 — Report versioned risk reasons for each receipt. Preserve a rules fallback when ML evidence is insufficient. Low value alone cannot reach the minimum review threshold.
* FR5 — Persist events, stream authenticated updates, support cursor replay and expose freshness.
* FR6 — Persist wallet-scoped output quarantine and release. Reappearing outputs retain their local exclusions.
* FR7 — Return an unsigned PSBT only for eligible outputs of one authorized watch. Revalidate availability. Reject missing funds, stale snapshots and invalid change.
* FR8 — Independent review precedes indicator publication. Never publish report evidence or infer a person's identity. Support withdrawal.
* FR9 — Present persisted aggregates, receipt links, educational content and observable empty, error and offline states.

## Non-functional targets

Use exact integer satoshis and UTC timestamps. Require zero unauthorized disclosures in the negative suite and zero duplicate alerts for unchanged snapshots. Label all demo data. Test keyboard navigation and responsive layouts against WCAG 2.2 AA. Use accessible manual review before claiming conformance.

For local evaluation use 100 synthetic accounts, 1,000 watches, 100,000 receipt records and 25 concurrent sessions. Target a read p95 of 500 ms, monitoring p95 of 30 seconds after provider visibility, alert p95 of 5 seconds after persistence, stale indicators within 60 seconds and reorganization recovery within 60 seconds for the isolated fixture. Exercise a simulated ten-minute data gap. A future hosted target of 99.5% monthly availability requires a separate monitored environment.

Scope excludes custody, key collection, signing, transaction broadcast, public networks, identity attribution and protections outside integrated coin selection. See ADR 0002 for local constraints. Acceptance evidence is recorded separately.
