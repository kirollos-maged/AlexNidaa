# Verification evidence

## Original teammate evidence

`original/` contains unchanged transcripts and the Role 5 audit trace. `synthetic-images/` contains the generated Role 2 before/after fixtures. The code explicitly uses synthetic records and generated images; format-valid identifiers and illustrative metadata must still be reviewed by the team before public release. No real patient data is intentionally included.

## Fresh release verification

The packaging environment executed `python scripts/verify.py` successfully for three selected standard-library workstreams. See `reverified/` for the fresh transcripts and audit trace. The smoke checker verifies exit codes and selected output markers, not a comprehensive new test suite. Role 5 itself reports 40/40 checks passing. Role 2 was not rerun: ExifTool, piexif and the invisible-watermark Python module were unavailable. Its supplied transcript reports the original results only. No GitHub Actions run has yet occurred.

| Workstream | Fresh result | Limit |
|---|---|---|
| Confidentiality | Skipped; original evidence supplied | Optional dependencies, image-only coverage, downgrade gap |
| Integrity | PASS (exit and marker checks) | Local SQLite, simulated storage/anchor |
| Availability | PASS (exit and marker checks) | Arithmetic only, no live load/recovery |
| Identity & access | PASS (40/40 internal checks) | Simulated IdP, SMS, time, dependencies and HTTP |

See `../security/evidence-index.csv` for per-requirement pointers and `../docs/Decisions.md` for open validation. Fresh logs are not byte-for-byte expected to match originals (e.g. hash timings). The original scripts remain unchanged.
