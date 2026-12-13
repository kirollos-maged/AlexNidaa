# Proposed architecture

![Logical architecture](diagrams/architecture.svg)

The system is a proposed cloud architecture rather than a deployed service. Client identities enter through a protected edge (TLS 1.3, WAF, rate limiting). The application tier spans three availability zones and uses policy decisions on verified server-side object attributes. Internal service links use mTLS in the design. Storage holds encrypted file data and wrapped per-file keys; KMS manages the per-room key hierarchy. Database, protected audit storage and a queue support metadata, evidence and jobs.

## Mission Room lifecycle

```mermaid
flowchart LR
 A[Duty Officer request] --> B[Distinct Commander approval + fresh MFA]
 B --> C[Active room: 72h default]
 C --> D[Revoke room grants and links]
 D --> E[Read-only encrypted archive: 90d]
 E --> F[Verified key disposal: proposed]
```

| Folder | Floor | Access example |
|---|---|---|
| Medical Triage | Restricted | Treating staff read/write; paramedic upload only |
| Hazard & Drone Maps | Confidential | Assigned police/civil defense read/write |
| Shelter & Logistics | Internal | Authorized relief access |

### Key hierarchy

Generate a per-file DEK and encrypt the payload using AES-256-GCM. Wrap the DEK with a per-room KMS-managed KEK. Store ciphertext and wrapped DEK, not plaintext keys. At closure, re-wrap under a room-specific archive key managed by legal custody. Erasure requires destruction of all recoverable key copies; no actual cloud KMS lifecycle test is included.

### Authorization flow

Authenticate → validate session → obtain trusted object attributes → verify role/agency/incident/room/label/action → verify required dependencies → apply masking or decryption as appropriate → verify integrity and record the required audit event → return authorized response. If policy or required KMS is unavailable, fail closed; sensitive audit failures also block operations. This is a logical policy sequence, not a claim that the demos are integrated.

### Availability assumptions

Four app instances per zone; 30 RPS per instance is an unmeasured sizing assumption. Three zones give 360 RPS nominal and 240 RPS after one-zone loss (225 RPS burst target). RTO 5 min ≤ MTD 15 min. Active triage RPO 0 requires synchronous acknowledged writes within the designed failure domain. Cross-region zero loss is not guaranteed. See Role 4 calculation output.
