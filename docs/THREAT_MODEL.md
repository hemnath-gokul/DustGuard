# Local release threat model

Assets include private watch associations, credentials, report evidence, exclusion state, RPC access and the integrity of the displayed snapshot. Trust boundaries separate browser, API, database, worker, local node, reviewers and public indicators.

| Risk | Likelihood / impact before controls | Control and evidence | Residual risk |
| --- | --- | --- | --- |
| Session theft or replay | Medium / high | Argon2id, opaque cookie digests, same-origin policy, CSRF and family rotation. test_cookie_rotation_reuse | A compromised local browser or host can still expose data. Require TLS and secure cookies outside loopback. |
| Cross-account reads or writes | Medium / critical | Explicit ownership queries, restricted projections and negative tests across watches, detections, reports, SSE and builder. test_denial and test_revoked_session_and_secure_projection | Preserve coverage on new endpoints. |
| Unauthorized privileges | Medium / high | Registration cannot choose a role. Local operator role assignment revokes sessions. Admin policy and analyst transitions are checked server-side. | Operator and database administrators remain trusted. |
| Quarantine bypass or stale plan | Medium / high | Wallet locks, exclusions, network and availability checks, mature confirmed inputs. test_provider_final_recheck and test_bitcoin_core | Prior exported plans remain usable elsewhere. External applications can ignore quarantine. |
| Poisoned or incomplete chain view | Medium / high | Isolated, credentialed RPC, method allowlist, stable snapshots and explicit degraded state. Regtest reorg and outage tests. | A compromised provider can lie. Full rescan time grows with chain size. |
| False attribution and model misuse | High / high | Review threshold above low-value-only evidence, independent moderation, withdrawal and unpublished private evidence. test_role_and_moderation | Human reviewers can err. No real-world classifier performance has been validated. |
| Data retention or disclosure | Medium / high | No access logs in Compose, redacted validation and database parameters, watch deletion and retention cleanup. test_quarantine_is_local_and_builder_never_signs | Submitted evidence can contain personal data. Local database access and backups require owner protection. |
| Availability and abuse | Medium / medium | Registration throttling, general request limits, watch and chain caps, stale status and durable alerts. Local read benchmark. | In-process limits reset at restart. Connections and long streams need proxy limits for hosting. |
| Untrusted model artifacts | Low / high | Offline training from synthetic records only. No serialized model loading in the server. | Real models require provenance and deployment review. |

Decision for the current release is local use with isolated test data. No independent penetration test, formal accessibility certification or production authorization is implied.
