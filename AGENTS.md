# DustGuard repository instructions
- Read project/PROGRESS.md and the selected task prompt; load only relevant specs.
- Inspect git status and existing code before editing. Preserve user changes.
- Follow approved contracts; record material changes in docs/adr/.
- Never request private keys or seed phrases, broadcast transactions, or test on third-party wallets.
- Use integer satoshis; quarantine is local to integrated coin selection.
- Never fabricate live data, ML metrics, or test results. Label demo data.
- Enforce tenant isolation and server-side authorization; redact wallet associations and secrets.
- Run targeted tests, then relevant broader checks. Report commands and actual outcomes.
- Update project/PROGRESS.md and TASKS.md after verified work; keep handoff concise.
- Do not commit, push, deploy, install external skills, or incur costs without approval.
- Use local skills in .agents/skills when relevant; inspect their instructions before use.
- Stop at phase gates. If a contract is ambiguous, document the blocker rather than inventing behavior.

## Context routing
Product: docs/PROJECT_SPEC.md; architecture: docs/ARCHITECTURE.md; API: docs/API_CONTRACT.md; database: docs/DATABASE_SCHEMA.md; blockchain: docs/BLOCKCHAIN_SPEC.md; ML: docs/ML_SPEC.md; security: docs/SECURITY_SPEC.md; UI: docs/UI_UX_SPEC.md. Read only the relevant file and related code/tests.
