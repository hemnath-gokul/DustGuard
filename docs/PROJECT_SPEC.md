# Project Spec

Status: adopted for the bounded local release. See ADR 0002 for the regtest, ownership and model limitations.

Four modules: near-real-time watch-only Bitcoin monitoring; explainable hybrid dust detection; UTXO quarantine and unsigned transaction construction; moderated threat intelligence and awareness. Roles: guest, wallet user, analyst, admin. Users can register addresses, inspect transactions and reasons, receive alerts, quarantine/release outputs, submit reports. Analysts moderate evidence; admins manage policies and audit. Non-goals: custody, signing, broadcasting, identity discovery, guaranteed external-wallet protection, multi-chain MVP. A small output alone is not proof of attack.
