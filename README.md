# AlexNidaa

**Multi-Agency Crisis File Sharing and Mission Room Platform**

![Status](https://img.shields.io/badge/status-academic%20prototype-blue)
![Security](https://img.shields.io/badge/domain-SSDLC%20%26%20cybersecurity-red)
![Python](https://img.shields.io/badge/prototype-Python%203.10%2B-yellow)
![License](https://img.shields.io/badge/license-MIT-green)

AlexNidaa is a secure, cloud-based crisis collaboration platform designed for Alexandria Governorate emergency response operations. It creates isolated, temporary **Mission Rooms** for agencies such as hospitals, civil defense, ambulance providers, police units, and relief organizations.

The platform enables cross-agency file exchange while enforcing least privilege, classification-based access control, encryption, masking, integrity verification, auditability, and automatic access revocation.

## Table of Contents

- [Project Overview](#project-overview)
- [Mission Room Scenario](#mission-room-scenario)
- [Key Features](#key-features)
- [Participating Organizations](#participating-organizations)
- [Security Architecture](#security-architecture)
- [Core Security Controls](#core-security-controls)
- [Operational Requirements](#operational-requirements)
- [Project Structure](#project-structure)
- [Evidence and Prototype Scope](#evidence-and-prototype-scope)
- [Documentation](#documentation)
- [Contributing](#contributing)
- [License](#license)
- [Disclaimer](#disclaimer)

## Project Overview

During floods, severe storms, structural collapses, and other major emergencies, independent response organizations need to exchange sensitive operational files quickly. Permanent shared folders and informal communication channels introduce serious confidentiality, integrity, and accountability risks.

AlexNidaa addresses this by dynamically provisioning a Mission Room for each incident. Each room:

- Is isolated by agency, incident, role, and attributes
- Uses predefined folder templates and classification floors
- Is protected by per-room and per-file cryptographic controls
- Automatically expires after a configured Time-to-Live
- Sends records to a restricted archive after incident closure
- Produces an append-only, tamper-evident audit trail

The project is presented as a complete academic SSDLC portfolio covering requirements, risk analysis, secure design, operational resilience, and verification evidence.

## Mission Room Scenario

The operational walkthrough uses a building-collapse incident in Moharam Bek district:

1. Alexandria Crisis Command receives incident dispatch **INC-8841**.
2. A Duty Officer requests a 72-hour Mission Room.
3. A separate Crisis Director approves the request using MFA.
4. AlexNidaa provisions `MR-2026-ALEX-09`.
5. Only 140 relevant personnel are activated.
6. Agency-specific folders are created:
   - `01_Medical_Triage`
   - `02_Hazard_&_Drone_Maps`
   - `03_Shelter_&_Logistics`
7. Files are uploaded, masked, verified, and audited.
8. At TTL expiry, access tokens are revoked and the room is archived.
9. Records remain in restricted cold storage for 90 days before controlled cryptographic erasure.

> The 90-day archive period is the approved academic baseline. Production retention must be validated and approved under applicable law and organizational policy.

## Key Features

| Capability | Description |
|---|---|
| Dual-control provisioning | A Duty Officer initiates room creation and a distinct Crisis Director approves it with MFA. |
| RBAC + ABAC | Access is evaluated using agency, role, incident membership, clearance, and active-room context. |
| Sensitive data classification | Public, Internal, Confidential, and Restricted labels are required for every file. |
| Envelope encryption | Confidential and Restricted files use AES-256-GCM with unique per-file data keys and per-room key wrapping. |
| Server-side data masking | Medical identifiers are hidden or transformed according to the viewer's role. |
| Integrity verification | SHA-256 hashes detect modified, substituted, or corrupted objects before download. |
| Automated TTL enforcement | Room access is revoked after 72 hours by default and volunteer accounts return to suspended status. |
| Tamper-evident auditing | Authentication, authorization, file, room, archive, and administrative events are recorded in a hash chain. |
| Secure file handling | Upload allowlists, 50 MB limits, metadata sanitization, file-watermarking, and share-link controls are enforced. |
| Fail-secure behavior | Authorization, KMS, or required audit dependencies returning unavailable cause sensitive access to be denied. |

## Participating Organizations

The design connects approximately 4,500 users across 19 entities:

| Sector | Entities | Primary Responsibilities |
|---|---|---|
| Crisis Command | Alexandria Governorate Crisis and Disaster Operations Room | Provision and approve incident workspaces |
| Hospitals | 6 facilities | Receive triage data, review medical records, publish ICU capacity |
| Police and Civil Defense | 4 units | Share structural assessments and hazard or drone maps |
| Ambulance Services | 5 providers | Upload field triage data and retrieve road and hazard maps |
| Relief Organizations | 3 NGOs | Access shelter logistics and receive masked casualty summaries |

Emergency rooms activate only personnel relevant to the incident and geographic area.

## Security Architecture

```mermaid
flowchart LR
    U["Field and Command Users"] --> G["API Gateway / WAF"]
    G --> IAM["Identity and Access Management"]
    G --> API["Application and Policy Services"]
    API --> AUTH["RBAC + ABAC Authorization"]
    API --> CLS["Classification and Masking"]
    API --> HASH["SHA-256 Integrity Service"]
    API --> AUDIT["Append-only Audit Store"]

    API --> DB["Transactional Database"]
    API --> OBJ["Encrypted Object Storage"]
    API --> KMS["Multi-zone HSM-backed KMS"]

    OBJ --> HOT["Active Mission Room Storage"]
    HOT --> TTL["TTL and Revocation Service"]
    TTL --> COLD["Immutable 90-day Cold Archive"]
```

The design separates:

- **Requesting authority** from **approval authority**
- **Data ownership** from **custodial administration**
- **Operational access** from **archive and legal access**
- **Application permissions** from **key-management permissions**
- **Audit persistence** from normal application database writes

## Core Security Controls

| Security area | Implemented design control |
|---|---|
| Authentication | MFA for official personnel and short-lived OTP for activated volunteers |
| Authorization | Least privilege, agency/room/incident constraints, and explicit folder floors |
| Encryption | TLS 1.3 in transit and AES-256-GCM envelope encryption at rest |
| Privacy | Server-side masking rules and minimum disclosure views |
| Integrity | SHA-256 upload hashes, pre-download verification, and chained audit records |
| Session management | Five-failure account lockout and 15-minute idle-session expiration |
| Sharing | Anonymous links only for Public files; all other sharing is membership or authentication controlled |
| Availability | Multi-zone deployment, load balancing, auto-scaling, health monitoring, and failover |
| Recovery | 5-minute RTO, 0-minute RPO for active triage data, isolated backups, and restore verification |
| Audit | Immutable event retention with periodic and on-demand chain verification |

## Operational Requirements

| Metric | Target |
|---|---:|
| Monthly availability | 99.95% |
| Maximum monthly downtime | 21.6 minutes |
| Normal concurrent users | 120 |
| Peak concurrent users | 2,200 |
| Peak request load | 150 requests/second |
| API response target | Under 2 seconds |
| Maximum file size | 50 MB |
| Mission Room TTL | 72 hours |
| Idle session timeout | 15 minutes |
| Archive retention | 90 days |
| Recovery Time Objective | 5 minutes |
| Recovery Point Objective | 0 minutes for active triage data |

These figures are an engineering design baseline. Peak-load, failover, restore, and recovery targets require realistic acceptance testing before production use.

### Folder Classification Floors

| Folder | Minimum classification |
|---|---|
| Medical Triage | Restricted |
| Hazard and Drone Maps | Confidential |
| Shelter and Logistics | Internal |

Uploads below a folder's classification floor are rejected. Exception flows that publish a sanitized Public derivative require independent review and an allowed publication location.

## Project Structure

```text
.
├── README.md
├── LICENSE
├── SECURITY.md
├── .gitignore
└── docs/
    └── AlexNidaa_Complete_Project_Redesigned.pdf
```

## Evidence and Prototype Scope

The supplied portfolio documents a five-role SSDLC project:

1. Security Requirements and Risk Analyst
2. Security Architect and Confidentiality Designer
3. Secure Implementation and Integrity Analyst
4. Reliability and Recovery Architect
5. Principles and Control Mapping Analyst

The local evidence includes:

- 40 Role 5 prototype checks passed locally
- MFA, dual-control, account lockout, RBAC/ABAC, timeout, and fail-secure demonstrations
- Role 2 and Role 3 demonstration evidence supplied by the original portfolio team
- Repeated capacity and recovery calculations

### Evidence Limitations

The prototype is an academic policy demonstration, not a production platform:

- No real external IdP or SMS provider is used
- No real cloud KMS or object storage is deployed
- No real patient or National ID data is used
- Production latency and distributed failover are not benchmarked
- The 90-day cryptographic-erasure process is designed but not executed
- Planned load and recovery acceptance tests are not represented as completed results

## Documentation

- [Complete Project Portfolio](docs/AlexNidaa_Complete_Project_Redesigned.pdf) - full operational scenario, SRS, CVSS risk register, security design, recovery calculations, and control mapping

## Contributing

This repository primarily publishes the academic project portfolio. Contributions should:

- Preserve evidence scope and clearly distinguish design from executed verification
- Avoid adding synthetic or real sensitive personal data
- Add traceable requirements and test identifiers
- Keep documented security claims consistent with the SRS and risk register
- Re-run or clearly label planned acceptance tests

Do not submit production credentials, private keys, medical records, or real National IDs.

## License

This project is released under the [MIT License](LICENSE).

## Disclaimer

AlexNidaa is an academic SSDLC concept and prototype portfolio. It must not be used as a production crisis-management or healthcare system without independent legal review, security testing, privacy impact assessment, operational certification, and compliance validation..
