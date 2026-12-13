<div align="center">

# AlexNidaa | Secure Mission Rooms

**Security engineering for multi-agency crisis response**

![Scope](https://img.shields.io/badge/scope-academic%20architecture-164E63) ![Python](https://img.shields.io/badge/prototypes-Python-3776AB) ![Requirements](https://img.shields.io/badge/requirements-26-0F766E) ![Status](https://img.shields.io/badge/deployment-not%20deployed-64748B)

[Technical report](docs/AlexNidaa_Technical_Report.pdf) · [Architecture](docs/Architecture.md) · [Threat model](docs/Threat_Model.md) · [Evidence](evidence/README.md) · [Contributors](CONTRIBUTORS.md)

</div>

## Why AlexNidaa?

Emergency responders need to exchange medical records, hazard maps and shelter information without granting universal access. AlexNidaa proposes an isolated, time-bound **Mission Room** per incident, with access conditioned on role, agency, incident and object sensitivity. The design targets 19 participating entities and 4,500 registered users in an illustrative Alexandria crisis-response scenario.

> **Project status:** an academic security architecture, four independent local Python demonstrations/calculation scripts and an evidence portfolio. No live cloud service, real patient records, measured production SLA, or certification is claimed. This is not an operational emergency response system.

![Proposed architecture](docs/diagrams/architecture.svg)

## Security engineering scope

| Workstream | Deliverable | Contribution |
|---|---|---|
| 01 · Requirements & risk | A | 26 security requirements, 14 risk scenarios, traceability |
| 02 · Confidentiality | B | Classification, masking, encryption design, sharing, metadata and watermark demonstrations |
| 03 · Integrity | C | Input validation, parameterized SQL, file hashes, reconciliation and tamper-evident audit |
| 04 · Availability | D | Multi-zone sizing, downtime budget, recovery targets and runbook |
| 05 · Principles & AAA | E | Ten secure design principles, four attacker profiles, access-control prototype and integrated mapping |

## Evidence at a glance

| Area | Selected evidence | Scope |
|---|---|---|
| Confidentiality | 100 sampled masked responses; image metadata and watermark tests; label/link/TTL cases | Original teammate transcript; optional dependencies needed to rerun |
| Integrity | SQL parameterization, hash mismatch, rollback, retry and audit-tamper examples | Local SQLite/Python demo; rerun by smoke checker |
| Availability | 21.6 min/month budget; 240 RPS modeled capacity after one-zone loss | Arithmetic under assumptions; not load/failover measurement |
| Identity & access | 40/40 checks across SR-01–05 and SR-19 | Local prototype with simulated time and dependencies |

## Reproduce locally

Python 3.10+ recommended. From the repository root:

```bash
python scripts/verify.py
```

This runs the **standard-library** integrity, availability and identity scripts in separate local run directories; checks selected transcript markers and requires the identity demo's 40/40 result. It writes a fresh transcript set into `runs/` (ignored by Git). The original transcripts remain unchanged. This is a smoke verification, not a complete acceptance test suite.

For confidentiality, first install the optional dependencies and ExifTool (see [prototype instructions](prototypes/confidentiality/README.md)):

```bash
python -m pip install -r prototypes/confidentiality/requirements.txt
python scripts/verify.py --exiftool /path/to/exiftool
```

On Windows, use the path to `exiftool.exe` in quotes. No cloud account, external service, API key or live target is needed. Tests use synthetic fixtures. Never substitute actual patient records or credentials.

## Repository map

```text
AlexNidaa/
├── README.md
├── CONTRIBUTORS.md
├── CONTRIBUTING.md
├── docs/             # public technical report, architecture, threat model, decisions
├── security/         # control mapping, risk register, requirements index
├── prototypes/       # original independent teammate scripts
├── evidence/         # original transcripts, synthetic images, fresh verification
├── scripts/          # reproducibility wrapper
└── .github/          # standard-library smoke CI
```

## Decisions and limitations

The academic baseline is **72-hour room lifetime, 15-minute idle timeout and 90-day archive retention**. A prior five-year assumption is superseded for this portfolio; production retention and key destruction require separate approval and verification. The original classification demo permits a public downgrade of a hazard map despite its Confidential floor; the proposed resolution is a separately approved sanitized derivative. The source demo is intentionally retained, not silently fixed. See [decisions](docs/Decisions.md) and [verification limits](evidence/README.md).

## Team & publication

Built by five contributors for an academic secure software development project at Alexandria National University (Fall 2026). Each workstream has its own contribution credit; contributors should fill in their own verified names and profile links in [CONTRIBUTORS.md](CONTRIBUTORS.md). No institutional endorsement is implied.

**Publication gate:** keep private until all contributors approve the release, review synthetic fixture identifiers and generated images, and agree on redistribution rights and license. No open-source license has been selected. See [license status](LICENSE_STATUS.md).
