#!/usr/bin/env python3
"""AlexNidaa - Role 3 (Integrity Engineer) local verification demo.
Evidence for Deliverable C.10. Synthetic data only, local in-memory SQLite lab, standard library only.
Two separate stores: `db` (application data + integrity table) and `audit_db` (audit log).
Run:  python3 alexnidaa_role3_demo.py
"""
import sqlite3, hashlib, hmac, json, re, datetime, os, time

def hr(t): print(f"\n===== {t} =====")
def sha256(b): return hashlib.sha256(b).hexdigest()

# ---------------------------------------------------------------- application store (SR-12, SR-13)
db = sqlite3.connect(":memory:", isolation_level=None)      # explicit transactions
db.execute("PRAGMA foreign_keys = ON")
SCHEMA_TRIGGERS = """
CREATE TRIGGER integrity_ref_no_update BEFORE UPDATE ON integrity_ref
  BEGIN SELECT RAISE(ABORT, 'integrity_ref is insert-only'); END;
CREATE TRIGGER integrity_ref_no_delete BEFORE DELETE ON integrity_ref
  BEGIN SELECT RAISE(ABORT, 'integrity_ref is insert-only'); END;
"""
db.executescript("""
CREATE TABLE users(user_id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL,
                   agency TEXT NOT NULL, password_hash TEXT NOT NULL);
CREATE TABLE rooms(room_id TEXT PRIMARY KEY, incident_id TEXT NOT NULL,
                   ttl_hours INTEGER NOT NULL CHECK (ttl_hours BETWEEN 1 AND 168));
CREATE TABLE files(file_id TEXT PRIMARY KEY,
                   room_id TEXT NOT NULL REFERENCES rooms(room_id) ON DELETE RESTRICT,
                   folder TEXT NOT NULL,
                   file_name TEXT NOT NULL,
                   label TEXT NOT NULL CHECK (label IN ('Public','Internal','Confidential','Restricted')),
                   uploader INTEGER NOT NULL REFERENCES users(user_id));
CREATE TABLE integrity_ref(file_id TEXT PRIMARY KEY REFERENCES files(file_id) ON DELETE RESTRICT,
                   sha256 TEXT NOT NULL CHECK (length(sha256) = 64));
""" + SCHEMA_TRIGGERS)
db.executemany("INSERT INTO users VALUES(?,?,?,?)", [
    (1, "civdef.u0412", "Civil Defense", "argon2id$SYNTH$aaaa1111"),
    (2, "paramedic.u2231", "Ambulance", "argon2id$SYNTH$bbbb2222")])
db.executemany("INSERT INTO rooms VALUES(?,?,?)", [
    ("MR-2026-ALEX-09", "INC-8841", 72), ("MR-2026-ALEX-10", "INC-8850", 48)])
store = {}                                   # stand-in for object storage

# ---------------------------------------------------------------- audit store (SR-15)
audit_db = sqlite3.connect(":memory:", isolation_level=None)
AUDIT_TRIGGERS = """
CREATE TRIGGER audit_no_update BEFORE UPDATE ON audit_log
  BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
CREATE TRIGGER audit_no_delete BEFORE DELETE ON audit_log
  BEGIN SELECT RAISE(ABORT, 'audit_log is append-only'); END;
"""
audit_db.executescript("CREATE TABLE audit_log(seq INTEGER PRIMARY KEY, body TEXT NOT NULL, "
                       "prev_hash TEXT NOT NULL, entry_hash TEXT NOT NULL);" + AUDIT_TRIGGERS)
audit_state = {"down": False, "anchor": None}
def log(event, actor, **fields):
    if audit_state["down"]: raise RuntimeError("audit store unavailable")
    row = audit_db.execute("SELECT seq, entry_hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    seq, prev = (row[0] + 1, row[1]) if row else (1, "0" * 64)
    body = json.dumps({"seq": seq, "ts": "2026-12-10T21:40:%02d+02:00" % (seq % 60), "event": event,
                       "actor": actor, **fields}, sort_keys=True)
    eh = sha256((prev + body).encode())
    audit_db.execute("INSERT INTO audit_log VALUES(?,?,?,?)", (seq, body, prev, eh))
    audit_state["anchor"] = (seq, eh)        # stand-in for the hourly KMS-signed anchor
def verify_chain():
    prev, n = "0" * 64, 0
    for seq, body, p, eh in audit_db.execute("SELECT * FROM audit_log ORDER BY seq"):
        if p != prev or sha256((prev + body).encode()) != eh: return False, seq
        prev, n = eh, seq
    a = audit_state["anchor"]
    if a and (n, prev) != a: return False, f"tail missing (anchor says seq {a[0]}, log ends at {n})"
    return True, None
def audit_hash_for(fid):
    for (body,) in audit_db.execute("SELECT body FROM audit_log ORDER BY seq"):
        e = json.loads(body)
        if e["event"] == "file_uploaded" and e["file_id"] == fid: return e["sha256"]

# ---------------------------------------------------------------- ingestion = one unit of work (SR-12, SR-13, SR-15)
def ingest(fid, room, folder, name, label, uploader, data):
    db.execute("BEGIN")
    try:
        db.execute("INSERT INTO files VALUES(?,?,?,?,?,?)", (fid, room, folder, name, label, uploader))
        h = sha256(data)                     # AFTER metadata scrubbing (SR-21), BEFORE encryption (SR-08)
        db.execute("INSERT INTO integrity_ref VALUES(?,?)", (fid, h))
        store[fid] = data
        log("file_uploaded", f"user{uploader}", file_id=fid, label=label, sha256=h)
        db.execute("COMMIT"); return h
    except Exception:
        db.execute("ROLLBACK"); store.pop(fid, None); raise
GEOJSON = json.dumps({"type": "Feature", "properties": {"name": "Evacuation point"},
                      "geometry": {"type": "Point", "coordinates": [29.9187, 31.2001]}}).encode()
h1 = ingest("F-0001", "MR-2026-ALEX-09", "02_Hazard_&_Drone_Maps", "evac_point.geojson", "Confidential", 1, GEOJSON)
ingest("F-0002", "MR-2026-ALEX-09", "01_Medical_Triage", "triage_sheet_17.pdf", "Restricted", 2, b"%PDF-1.7 synthetic triage sheet")
ingest("F-0003", "MR-2026-ALEX-10", "03_Shelter_&_Logistics", "shelter_roster.pdf", "Internal", 1, b"%PDF-1.7 synthetic shelter roster")

def counts(): return {t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in ("files", "integrity_ref")}
def verify_download(fid, who):
    ref = db.execute("SELECT sha256 FROM integrity_ref WHERE file_id=?", (fid,)).fetchone()[0]
    if hmac.compare_digest(sha256(store[fid]), ref):
        log("file_downloaded", who, file_id=fid, result="delivered"); return 200, "delivered"
    log("integrity_mismatch", "system", file_id=fid, expected=ref[:16], actual=sha256(store[fid])[:16])
    return 409, "blocked: integrity check failed, administrators alerted"
def cross_check(fid):
    ref = db.execute("SELECT sha256 FROM integrity_ref WHERE file_id=?", (fid,)).fetchone()[0]
    return "OK (reference matches audit copy)" if ref == audit_hash_for(fid) else "MISMATCH (reference differs from hash logged at upload)"

# ================================================================ 1) SR-12 parameterized query
hr("SR-12  SQL injection: vulnerable query vs parameterized query")
attack = "x' UNION SELECT user_id, username, password_hash, 'x', 'x', 0 FROM users --"
print("attacker input for 'search files in my room':", attack)
vuln = f"SELECT * FROM files WHERE room_id = 'MR-2026-ALEX-10' AND file_name LIKE '%{attack}%'"
print("\n[A] string-concatenated query (NOT used by AlexNidaa):")
leak = db.execute(vuln).fetchall()
print("   rows returned:", len(leak))
for r in leak: print("   LEAK ->", r[:3])
print("\n[B] parameterized query (SR-12):")
safe = "SELECT file_id, file_name, label FROM files WHERE room_id = ? AND file_name LIKE ?"
print("   rows returned:", len(db.execute(safe, ("MR-2026-ALEX-10", f"%{attack}%")).fetchall()), "-> payload treated as plain text")
print("   normal search 'roster' ->", db.execute(safe, ("MR-2026-ALEX-10", "%roster%")).fetchall())

hr("SR-12  Referential integrity and CHECK constraints")
def attempt(label, sql, args=()):
    try: db.execute(sql, args); print(f"{label}: ACCEPTED")
    except sqlite3.IntegrityError as e: print(f"{label}: REJECTED ({e})")
attempt("file in non-existent room        ", "INSERT INTO files VALUES('F-9','MR-FAKE','x','a.pdf','Public',1)")
attempt("label outside the four values    ", "INSERT INTO files VALUES('F-8','MR-2026-ALEX-09','x','a.pdf','Secret',1)")
attempt("delete room that still has files ", "DELETE FROM rooms WHERE room_id='MR-2026-ALEX-09'")
attempt("hash row without a file          ", "INSERT INTO integrity_ref VALUES('F-7', ?)", ("0" * 64,))

hr("SR-12 / SR-19  Single unit of work and fail-secure on audit failure")
before = counts()
try: ingest("F-0010", "MR-2026-ALEX-09", "x", "bad.pdf", "Secret", 1, b"%PDF")
except sqlite3.IntegrityError: pass
print("1) ingest with invalid label : rolled back; counts before", before, "after", counts())
audit_state["down"] = True
try: ingest("F-0011", "MR-2026-ALEX-09", "x", "ok.pdf", "Internal", 1, b"%PDF")
except RuntimeError as e: print("2) audit store down         : ingest DENIED (" + str(e) + "); counts", counts(), "| object stored:", "F-0011" in store)
audit_state["down"] = False

# ================================================================ 2) SR-13 hash verification
hr("SR-13  Hash verification before download")
print("reference SHA-256 stored at ingestion:", h1)
print("1) untouched file      ->", verify_download("F-0001", "paramedic.u2231"))
store["F-0001"] = store["F-0001"].replace(b"31.2001", b"31.2091")   # attacker moves evacuation point
print("2) one coordinate edited (31.2001 -> 31.2091), SHA-256 now:", sha256(store["F-0001"]))
print("   download attempt    ->", verify_download("F-0001", "paramedic.u2231"))

hr("SR-13  Insert-only reference table, forged reference and audit cross-check")
try: db.execute("UPDATE integrity_ref SET sha256=? WHERE file_id='F-0002'", (sha256(b"forged"),))
except sqlite3.DatabaseError as e: print("1) application role UPDATE of reference hash -> REJECTED (" + str(e) + ")")
print("2) privileged attacker drops the trigger, edits the object AND its reference hash")
db.execute("DROP TRIGGER integrity_ref_no_update")
store["F-0002"] = b"%PDF-1.7 FORGED triage sheet"
db.execute("UPDATE integrity_ref SET sha256=? WHERE file_id='F-0002'", (sha256(store["F-0002"]),))
db.executescript("CREATE TRIGGER integrity_ref_no_update BEFORE UPDATE ON integrity_ref "
                 "BEGIN SELECT RAISE(ABORT, 'integrity_ref is insert-only'); END;")
print("   download check alone ->", verify_download("F-0002", "u0001"), "<- fooled: object and reference agree")
print("   cross-check vs audit copy F-0002 ->", cross_check("F-0002"))
print("   cross-check vs audit copy F-0003 ->", cross_check("F-0003"))
data = os.urandom(50 * 1024 * 1024)
t = time.perf_counter(); sha256(data); ms = (time.perf_counter() - t) * 1000
print(f"3) cost: SHA-256 of a 50 MB file took {ms:.0f} ms on this machine (response target: 2000 ms, SR-17)")

# ================================================================ 3) SR-11 validation
hr("SR-11  Input validation rules (accept / reject)")
ALLOWED = {".pdf": b"%PDF", ".jpg": b"\xff\xd8\xff", ".png": b"\x89PNG", ".mp4": b"ftyp", ".geojson": b"{"}
LABELS = {"Public", "Internal", "Confidential", "Restricted"}
GOV = {"01","02","03","04","11","12","13","14","15","16","17","18","19","21","22","23","24","25","26","27","28","29","31","32","33","34","35","88"}
def valid_upload(name, size, head, label):
    if not re.fullmatch(r"[A-Za-z0-9_\-]{1,100}\.[A-Za-z0-9]{2,8}", name): return "name format"
    ext = "." + name.rsplit(".", 1)[1].lower()
    if ext not in ALLOWED: return "extension not on allowlist"
    if size < 1 or size > 50 * 1024 * 1024: return "size outside 1 B - 50 MB"
    sig = ALLOWED[ext]
    if not (head.startswith(sig) or (ext == ".mp4" and sig in head[:12])): return "content does not match extension"
    if label not in LABELS: return "label not one of four values"
    return None
def valid_national_id(s):
    if not re.fullmatch(r"\d{14}", s): return "must be exactly 14 digits"
    if s[0] not in "23": return "century digit must be 2 or 3"
    try: datetime.date((1900 if s[0] == "2" else 2000) + int(s[1:3]), int(s[3:5]), int(s[5:7]))
    except ValueError: return "invalid birth date"
    if s[7:9] not in GOV: return "unknown governorate code"
    return None
MB = 1024 * 1024
tests = [("triage_17.pdf", 2*MB, b"%PDF-1.7", "Restricted"), ("map.geojson", 1*MB, b'{"type"', "Confidential"),
         ("payload.exe", 1*MB, b"MZ\x90", "Public"), ("big_video.mp4", 51*MB, b"\x00\x00\x00\x18ftyp", "Internal"),
         ("renamed.pdf", 1*MB, b"MZ\x90\x00", "Internal"), ("../../etc/passwd.pdf", 1*MB, b"%PDF", "Public"),
         ("sheet.pdf", 1*MB, b"%PDF", "TopSecret")]
for n, s, hd, l in tests:
    r = valid_upload(n, s, hd, l)
    print(f"upload {n:<22} {s/MB:>4.0f} MB label={l:<12} -> {'ACCEPT' if r is None else 'REJECT (' + r + ')'}")
for nid in ["29901010212345", "2990101021234", "49901010212345", "29913010212345", "29901019912345", "2990101021234X"]:
    r = valid_national_id(nid)
    print(f"national id {nid:<16} -> {'ACCEPT' if r is None else 'REJECT (' + r + ')'}")

# ================================================================ 4) SR-14 batch reconciliation
hr("SR-14  Nightly archival batch: reconciliation and safe retry")
source = ["F-0001", "F-0002", "F-0003", "F-0004", "F-0005", "F-0006"]
dest = {}
def run_batch(batch_id, fail_after=None):
    sent = 0
    for fid in source:
        if fail_after is not None and sent == fail_after: raise ConnectionError("network drop")
        dest.setdefault(fid, batch_id)       # idempotent: an existing ID is never written twice
        sent += 1
def reconcile(batch_id):
    return {"batch": batch_id, "source": len(source), "dest": len(dest),
            "missing": [f for f in source if f not in dest], "duplicates_or_unexpected": [f for f in dest if f not in source]}
for attempt_no in (1, 2):
    try:
        run_batch("B-20261210", fail_after=4 if attempt_no == 1 else None)
        print(f"attempt {attempt_no}: transfer finished")
    except ConnectionError as e:
        print(f"attempt {attempt_no}: {e} after {len(dest)} files -> ALERT, batch marked FAILED, no commit")
    print("   reconcile:", reconcile("B-20261210"))
dest["F-0003-copy"] = "B-20261210"
print("injected duplicate ->", reconcile("B-20261210"), "-> ALERT, commit blocked")

# ================================================================ 5) SR-15 audit log tamper-evidence
hr("SR-15  Audit log: append-only enforcement, hash chain and anchor")
print("entries:", audit_db.execute("SELECT COUNT(*) FROM audit_log").fetchone()[0], "| chain valid:", verify_chain())
try: audit_db.execute("UPDATE audit_log SET body='{}' WHERE seq=2")
except sqlite3.DatabaseError as e: print("1) application role UPDATE of an entry -> REJECTED (" + str(e) + ")")
try: audit_db.execute("DELETE FROM audit_log WHERE seq=3")
except sqlite3.DatabaseError as e: print("2) application role DELETE of an entry -> REJECTED (" + str(e) + ")")
print("3) storage-level attacker removes the triggers and edits entry 2")
audit_db.execute("DROP TRIGGER audit_no_update")
audit_db.execute("UPDATE audit_log SET body = REPLACE(body, 'user2', 'someone.else') WHERE seq=2")
print("   chain valid:", verify_chain())
audit_db.execute("UPDATE audit_log SET body = REPLACE(body, 'someone.else', 'user2') WHERE seq=2")
print("   entry restored -> chain valid:", verify_chain())
audit_db.execute("DROP TRIGGER audit_no_delete")
last = audit_db.execute("SELECT MAX(seq) FROM audit_log").fetchone()[0]
audit_db.execute("DELETE FROM audit_log WHERE seq=?", (last,))
print(f"4) attacker deletes the last entry (seq {last}) -> chain valid:", verify_chain())
print("sample entry:", audit_db.execute("SELECT body FROM audit_log WHERE seq=1").fetchone()[0])
