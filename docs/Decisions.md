# Design decisions and open work

| ID | Decision / trade-off | Status |
|---|---|---|
| ADR-01 | 19 participating entities: 18 response entities + central command; roster details require team confirmation. | Academic interpretation |
| ADR-02 | 90 days from archive entry replaces five-year assumption; 72h active room lifetime remains separate. | Academic baseline; legal policy open |
| ADR-03 | Per-room archive key rather than annual common key, to support different expiry dates. | Proposed; real key destruction untested |
| ADR-04 | Preserve Confidential hazard originals; propose approved sanitized public derivative. | Proposed; original demo downgrades the original, conflicting with floor |
| ADR-05 | Fail closed for required authz/KMS and sensitive audit writes; availability restored by redundancy, not bypass. | Local logic tested; live recovery untested |
| ADR-06 | MFA and temporary lockout lower credential abuse risk but SMS phishing/SIM swap and deliberate lockout remain. | Design and partial local checks |
| ADR-07 | Visible/covert watermarks support attribution, not guaranteed prevention; camera capture and document/video coverage remain open. | Image evidence only |

## Production validation backlog

- Verify real IAM configuration, password/seed storage, TLS/mTLS, and KMS envelope/erasure lifecycle.
- Enforce folder floor during reclassification; validate commander identity, approval window and propagation across nodes.
- Perform automated non-production PII scan; validate video and document metadata/watermark coverage.
- Execute peak load, one-zone failure, live RTO/RPO, backup restore, alerting and failover tests.
- Verify audit WORM storage, signed anchors and cross-service transactions; validate rollback under distributed failure.

The public portfolio summarizes design and evidence, not formal compliance or certification. The academic source documents are intentionally excluded from this repository draft.
