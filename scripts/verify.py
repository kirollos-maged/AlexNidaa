#!/usr/bin/env python3
"""Run local synthetic prototypes in separate directories; check selected evidence markers."""
import argparse
import pathlib
import os
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

CASES = {
    "integrity": ("alexnidaa_role3_demo.py", ["rows returned: 0", "blocked: integrity check failed", "MISMATCH", "tail missing", "injected duplicate"]),
    "availability": ("alexnidaa_role4_calcs.py", ["21.6 min", "240 RPS", "margin 10 min"]),
    "identity-and-access": ("alexnidaa_role5_demo.py", ["RESULT: 40/40 checks passed."]),
}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exiftool", help="optional absolute/path to ExifTool executable")
    args = parser.parse_args()
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)
    cases = dict(CASES)
    if args.exiftool:
        cases["confidentiality"] = ("alexnidaa_role2_demo.py", ["responses sampled: 100", "result: PASS", "match=True"])
    failed = []
    for name, (script, markers) in cases.items():
        work = runs / name
        work.mkdir(exist_ok=True)
        command = [sys.executable, str(ROOT / "prototypes" / name / script)]
        if name == "confidentiality":
            import shutil
            tool = shutil.which(args.exiftool) or str(pathlib.Path(args.exiftool).resolve())
            command.extend([tool, str(work / "images")])
        result = subprocess.run(command, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        (work / "transcript.txt").write_text(result.stdout, encoding="utf-8")
        missing = [m for m in markers if m not in result.stdout]
        ok = result.returncode == 0 and not missing
        print(f"{name}: {'PASS' if ok else 'FAIL'} (exit={result.returncode}; missing markers={missing})")
        if not ok:
            failed.append(name)
    if not args.exiftool:
        print("confidentiality: SKIPPED (optional ExifTool and Python dependencies required)")
    print(f"Smoke verification: {len(cases)-len(failed)}/{len(cases)} selected workstreams passed")
    return bool(failed)

if __name__ == "__main__":
    raise SystemExit(main())
