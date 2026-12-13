# Blockchain Spec

Status: local regtest contract. Limit to an unpruned chain of 2,000 blocks and 500 pending transactions. P2WPKH only. On change the worker rebuilds the bounded snapshot, preserving the last good view on failure. A 45-second freshness limit blocks stale construction. Scan every five seconds, retry failed reads after ten seconds.

Use provider abstraction with network identity, block cursor, transaction retrieval and reconciliation. Outpoint identity is network+txid+vout. Handle duplicate events, mempool replacement, spent outputs, reorgs and outages. Distinguish unconfirmed/confirmed/orphaned state. Dust policy depends on script and fee assumptions; low value is evidence only. No single sender assumption. Quarantine persists per authorized wallet; unsigned builder excludes quarantined outputs and revalidates availability before construction. No signing or broadcast. Test with regtest and authorized fixtures.
