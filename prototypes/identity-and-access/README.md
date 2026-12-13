# Role 5 — identity-and-access

Original teammate script, unchanged. Six security requirements and 40 checks. HMAC TOTP, random codes and session tokens are local; external IdP/SMS, dependency outages, time and HTTP responses are simulated. Generates audit_events.json in its working directory.

Run `python scripts/verify.py` from root, or run `alexnidaa_role5_demo.py` in an isolated working directory. Compare with `evidence/original/identity-and-access.txt`.
