# Role 2 — confidentiality

Original teammate Python script, preserved unchanged. It generates synthetic records and artificial image fixtures. Requires Python, `requirements.txt`, and an installed ExifTool executable. From root:

```bash
python -m pip install -r prototypes/confidentiality/requirements.txt
python prototypes/confidentiality/alexnidaa_role2_demo.py /path/to/exiftool runs/confidentiality
```

Compare the generated output with `evidence/original/confidentiality.txt`. Timestamps, age bands and compression measurements may vary. Original transcript reports masking, image metadata, sharing/TTL, classification and watermark results. This script includes format-valid synthetic IDs and illustrative coordinates; review them before publication. The original downgrade case demonstrates approval but does not enforce the hazard folder floor. It is retained as evidence of a design gap. No actual KMS encryption, SMS, storage or cloud service is invoked. Optional dependencies are not locked because the original environment was not documented; pin versions after a clean successful team rerun.
