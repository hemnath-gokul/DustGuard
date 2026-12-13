# DustGuard — Codex engineering harness bootstrap

## Objective
Create a concise, repository-local engineering harness for DustGuard, a defensive cryptocurrency dusting detection and wallet privacy platform. Do not implement application code yet.

## Preflight
Inspect git status, existing instructions, documentation and available skills. Preserve existing work. Report proposed files and conflicts; wait for approval before writing. Use the installed skill creator if available. Do not install third-party dependencies or skills without approval.

## Product baseline
React/TypeScript/Vite frontend; FastAPI modular monolith; PostgreSQL; Redis when justified; Bitcoin regtest for deterministic tests and Signet for live integration; scikit-learn and NetworkX. Four modules: transaction monitoring, explainable hybrid detection, UTXO quarantine and privacy-aware unsigned transaction construction, moderated threat intelligence. Treat these as proposed decisions pending approval. Never request keys or seed phrases, broadcast transactions, or experiment on third-party wallets. Quarantine applies only to integrated coin selection. Small outputs alone do not prove attacks. Synthetic data cannot establish real-world model accuracy.

## Create a right-sized harness
- AGENTS.md: concise durable rules, scoped documentation pointers, verification commands once known, approval boundaries.
- docs/PROJECT_SPEC.md: requirements, non-goals, acceptance criteria for all four modules.
- docs/ARCHITECTURE.md: service boundaries, data flow, API and schema design pointers.
- docs/BLOCKCHAIN_SPEC.md: provider interface, integer satoshis, outpoints, reorgs, idempotency, quarantine semantics.
- docs/ML_SPEC.md: dataset provenance, temporal/group splits, baselines, metrics, explainability, limitations.
- docs/SECURITY_SPEC.md: threat model, tenant isolation, authentication, secrets, privacy, abuse controls.
- docs/UI_UX_SPEC.md: responsive accessible security dashboard, honest live/demo status, error states.
- docs/adr/: material architectural decisions only.
- project/ROADMAP.md: phased plan with measurable gates.
- project/PROGRESS.md: current phase, observed evidence, blockers and next task; keep concise.
- prompts/: one short file per approved phase, plus reusable review and handoff prompts.

Create additional API, schema, testing and deployment documents only when the corresponding phase needs them. Do not duplicate source-of-truth facts. Keep root AGENTS.md under approximately 100 lines as a target, not a hard requirement. Do not require reading all docs for every task.

## Local skills
Use .agents/skills/<name>/SKILL.md with valid YAML name and description. Descriptions must state specific triggers. Keep bodies procedural and concise. Create these workflows:
- implementation-strategy: scope risky changes, contracts, alternatives, acceptance tests.
- blockchain-security: verify network, outpoint identity, reorg handling, quarantine and unsigned-only boundaries.
- ml-validation: provenance, leakage checks, baselines, held-out metrics, no fabricated results.
- security-audit: authorization, tenant isolation, secret exposure, privacy, evidence-based findings.
- code-change-verification: discover and run relevant lint, type checks, tests and builds; report exact results.
- frontend-design: accessible responsive UI, real API states, clear demo labeling.
- database-migration: constraints, migration safety, rollback and integration tests.
- playwright-testing: isolated fixtures, key user flows, authorization and error states.
- devops-deployment: reproducible containers, CI, health checks, secret handling.
- docs-sync: update only documentation affected by verified changes.
- pr-review: findings by severity with file/line evidence, no merge.

Avoid redundant generic skills. Use scripts for deterministic repeated checks only when useful; validate scripts before running. Add scoped AGENTS.md files only where genuinely different rules apply.

## Phase sequence
0 requirements; 1 architecture and threat model; 2 foundation/auth; 3 blockchain ingestion; 4 rules and ML; 5 quarantine; 6 threat intelligence; 7 frontend; 8 security and integration tests; 9 deployment; 10 final validation.

## Phase prompt template
Each prompt must specify goal, relevant references, scope, non-goals, dependencies, measurable acceptance criteria, verification and stop condition. Reference existing specs rather than repeating them. Planning and implementation are separate approvals. Stop at the selected phase.

## Verification and reporting
Never claim tests passed unless executed successfully. Distinguish fixtures, live test-network observations and real-world evaluation. Record commands and failures. Do not hide regressions. No commits, pushes, deployments, paid infrastructure, destructive changes or external writes without authorization. After approved harness creation, check Markdown references, skill front matter, duplicated instructions and git diff --check. Report changed files, assumptions, unresolved questions and next recommended action. Do not start implementation.
