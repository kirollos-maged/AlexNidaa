# Threat model

## Scope and assets

Illustrative multi-agency emergency response: medical PHI/PII, hazard/GIS maps, credentials and session/share tokens, room keys, audit evidence and service availability. The four profiles below are hypothetical.

| Actor | Goal / capability | Main risk IDs | Mitigation |
|---|---|---|---|
| Malicious insider | Legitimate role; unauthorized disclosure, label or log abuse | R-07, R-10, R-14 | Dual control, audit, classification, watermark |
| Cybercriminal | External automation, stolen credentials, injection | R-02, R-06, R-13 | MFA, lockout, parameterization, credential protection |
| Curious/negligent responder | Valid low-privilege account, accidental sharing or object-ID probing | R-01, R-05, R-10, R-11 | Object policy, masking, expiry, metadata controls |
| Availability attacker | Traffic surge or resource exhaustion | R-04 | Rate limits, WAF, capacity, recovery |

## Trust boundaries

![Threat boundaries](diagrams/trust-boundaries.svg)

| Crossing | Threat | Enforcement |
|---|---|---|
| Untrusted client to edge | Account takeover, injection, flood | TLS, MFA, limits, validation |
| Application to policy/identity services | Wrong or stale grants, service impersonation | mTLS, server-side attributes, fail closed |
| Application to object/database storage | PHI exposure, tampering, SQL injection | Encryption, object-level authorization, parameterization, integrity checks |
| Application to audit/legal custody | Log deletion, unsafe downgrade, stale archive access | Separation of duties, protected logs, room-specific keys |

See the [risk register](../security/risk-register.csv) and [control mapping](../security/control-mapping.csv). CVSS scores in the academic source were scenario assessments, not verified exploit severity for a deployed system.
