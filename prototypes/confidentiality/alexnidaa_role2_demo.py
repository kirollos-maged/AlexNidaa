#!/usr/bin/env python3
"""
AlexNidaa — Role 2 (Confidentiality & Data Classification) verification demo.

Runs locally on SYNTHETIC data only (SR-24). Produces the evidence referenced in
Deliverable B.10 for SR-06, SR-07, SR-10, SR-20, SR-21, SR-22, SR-23 and SR-26.

Usage:  python3 alexnidaa_role2_demo.py <path-to-exiftool> <output-dir>
Needs:  pip install pillow piexif numpy opencv-python invisible-watermark
"""
import datetime as dt
import json
import os
import random
import re
import struct
import subprocess
import sys

import cv2
import numpy as np
import piexif
from imwatermark import WatermarkDecoder, WatermarkEncoder
from PIL import Image, ImageDraw

EXIFTOOL = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

ROOM = "MR-2026-ALEX-09"
INCIDENT = "INC-8841"
LABELS = ["Public", "Internal", "Confidential", "Restricted"]
RANK = {l: i for i, l in enumerate(LABELS)}
FOLDER_FLOOR = {                              # SR-22
    "01_Medical_Triage": "Restricted",
    "02_Hazard_&_Drone_Maps": "Confidential",
    "03_Shelter_&_Logistics": "Internal",
}
SCRUB_FOLDERS = {"01_Medical_Triage", "03_Shelter_&_Logistics"}   # SR-21

log_lines = []


def out(section, text):
    log_lines.append(f"\n===== {section} =====\n{text}")
    print(f"\n===== {section} =====\n{text}")


def now():
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=2))).replace(microsecond=0)


# ---------------------------------------------------------------- SR-10
def mask_name(n):                 # M-01
    return " ".join(w[0] + "*****" for w in n.split())


def mask_nid(n):                  # M-02
    return "X" * 10 + n[-4:]


def age_band(dob, ref):           # M-04
    d = dt.date.fromisoformat(dob)
    age = ref.year - d.year - ((ref.month, ref.day) < (d.month, d.day))
    lo = (age // 10) * 10
    return f"{lo}–{lo + 9}"


MEDICAL = {"treating_doctor", "treating_nurse"}
MASKED = {"crisis_commander", "police_officer", "civil_defense_engineer"}
NGO = {"relief_ngo_volunteer"}


def get_triage_record(rec, role):
    """API response layer: masking is applied server-side before data leaves the API."""
    if role in MEDICAL:
        return 200, dict(rec)
    if role in MASKED:
        return 200, {
            "record_id": rec["record_id"], "room_id": rec["room_id"],
            "full_name": mask_name(rec["full_name"]),            # M-01
            "national_id": mask_nid(rec["national_id"]),         # M-02
            "age_band": age_band(rec["date_of_birth"], dt.date.today()),  # M-04
            "diagnosis": "[REDACTED – MEDICAL]",                  # M-03
            # clinical_notes omitted                              # M-06
            "destination_hospital": rec["destination_hospital"],
        }
    if role in NGO:
        return 200, {
            "record_id": rec["record_id"],
            "age_band": age_band(rec["date_of_birth"], dt.date.today()),
            "destination_hospital": rec["destination_hospital"],
        }
    if role == "paramedic":
        return 403, {"error": "write-only access to 01_Medical_Triage (SR-04)"}
    return 403, {"error": "access denied (fail securely, SR-19)"}


def update_triage_record(field, value):
    """Masked values are display-only (B.7.3)."""
    if re.search(r"X{4,}|\*{3,}|\[REDACTED", value):
        return 422, {"error": f"masked value rejected for field '{field}'"}
    return 200, {"status": "updated"}


record = {   # SYNTHETIC patient — not a real person (SR-24)
    "record_id": "TR-0001", "room_id": ROOM, "incident_id": INCIDENT,
    "full_name": "Mahmoud Adel Saeed",
    "national_id": "29503150201234",
    "date_of_birth": "1995-03-15",
    "diagnosis": "Open tibia fracture; suspected crush injury",
    "clinical_notes": "Found under 2nd-floor stairwell; conscious; family reachable via neighbour.",
    "destination_hospital": "Al-Amiri University Hospital",
    "label": "Restricted",
}

for role in ["treating_doctor", "police_officer", "relief_ngo_volunteer", "paramedic"]:
    code, body = get_triage_record(record, role)
    out(f"SR-10  GET /rooms/{ROOM}/triage/TR-0001  as {role}",
        f"HTTP {code}\n" + json.dumps(body, ensure_ascii=False, indent=2))

code, body = update_triage_record("national_id", "XXXXXXXXXX1234")
out("SR-10 / B.7.3  PATCH national_id with a masked value",
    f"HTTP {code}\n" + json.dumps(body, ensure_ascii=False))

# 100-response sampling test (B.5 criterion for SR-10)
random.seed(7)
first = ["Mahmoud", "Ahmed", "Mona", "Sara", "Omar", "Nour", "Khaled", "Heba", "Youssef", "Aya"]
last = ["Saeed", "Hassan", "Ibrahim", "Farouk", "Mansour", "Salem", "Fathy", "Nabil"]
leaks = 0
samples = 0
for i in range(50):
    r = dict(record)
    r["full_name"] = f"{random.choice(first)} {random.choice(first)} {random.choice(last)}"
    r["national_id"] = "2" + f"{random.randint(80, 99):02d}{random.randint(1, 12):02d}{random.randint(1, 28):02d}" + "02" + f"{random.randint(0, 99999):05d}"
    for role in ["police_officer", "relief_ngo_volunteer"]:
        _, body = get_triage_record(r, role)
        blob = json.dumps(body, ensure_ascii=False)
        samples += 1
        if r["national_id"] in blob or r["full_name"] in blob or re.search(r"\b\d{14}\b", blob):
            leaks += 1
out("SR-10  Sampling test (police + NGO responses)",
    f"responses sampled: {samples}\nresponses containing a real name or a 14-digit National ID: {leaks}\nresult: {'PASS' if leaks == 0 else 'FAIL'}")

# ---------------------------------------------------------------- SR-21
def make_photo(path, gps, make, model, artist, seed):
    rng = np.random.default_rng(seed)
    arr = (rng.normal(128, 40, (480, 640, 3))).clip(0, 255).astype("uint8")
    img = Image.fromarray(arr)
    def dms(v):
        d = int(v); m = int((v - d) * 60); s = round(((v - d) * 60 - m) * 60 * 100)
        return ((d, 1), (m, 1), (s, 100))
    exif = {
        "0th": {piexif.ImageIFD.Make: make, piexif.ImageIFD.Model: model, piexif.ImageIFD.Artist: artist},
        "GPS": {piexif.GPSIFD.GPSLatitudeRef: "N", piexif.GPSIFD.GPSLatitude: dms(gps[0]),
                piexif.GPSIFD.GPSLongitudeRef: "E", piexif.GPSIFD.GPSLongitude: dms(gps[1])},
    }
    img.save(path, "JPEG", quality=90, exif=piexif.dump(exif))


def ingest(src, folder, dst):
    """Ingestion stage: scrub EXIF/XMP for Triage & Logistics folders by re-encoding pixels only."""
    if folder in SCRUB_FOLDERS:
        im = Image.open(src)
        clean = Image.frombytes(im.mode, im.size, im.tobytes())   # pixels only, metadata dropped
        clean.save(dst, "JPEG", quality=90)        # no exif= argument -> no metadata
    else:
        with open(src, "rb") as a, open(dst, "wb") as b:
            b.write(a.read())                      # geotags retained as operational content


def exif_dump(path):
    r = subprocess.run(["perl", EXIFTOOL, "-G1", "-s", "-Make", "-Model", "-Artist",
                        "-GPSLatitude", "-GPSLongitude", "-GPSPosition", path],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip() or "(no Make/Model/Artist/GPS tags found)"


d = os.path.join(OUT, "files")
os.makedirs(d, exist_ok=True)
moharam_bek = (31.19112, 29.91456)    # incident area (approximate)
make_photo(f"{d}/triage_photo_upload.jpg", moharam_bek, "FieldPhone", "FP-X1", "paramedic.u2231", 1)
make_photo(f"{d}/drone_thermal_upload.jpg", moharam_bek, "DroneCam", "TH-640", "civdef.u0412", 2)
ingest(f"{d}/triage_photo_upload.jpg", "01_Medical_Triage", f"{d}/triage_photo_stored.jpg")
ingest(f"{d}/drone_thermal_upload.jpg", "02_Hazard_&_Drone_Maps", f"{d}/drone_thermal_stored.jpg")

out("SR-21  exiftool — triage photo BEFORE ingestion (as uploaded by paramedic)", exif_dump(f"{d}/triage_photo_upload.jpg"))
out("SR-21  exiftool — triage photo AFTER ingestion (stored in 01_Medical_Triage)", exif_dump(f"{d}/triage_photo_stored.jpg"))
out("SR-21  exiftool — drone map AFTER ingestion (stored in 02_Hazard_&_Drone_Maps)", exif_dump(f"{d}/drone_thermal_stored.jpg"))

# ---------------------------------------------------------------- SR-07 / SR-22 / SR-20 / SR-06
store = {}


def upload(user, folder, name, label=None):
    if label is None:
        return 400, {"error": "sensitivity label required (SR-07)"}
    if label not in RANK:
        return 400, {"error": "invalid label value"}
    floor = FOLDER_FLOOR[folder]
    if RANK[label] < RANK[floor]:
        return 422, {"error": f"label '{label}' is below folder floor '{floor}' (SR-22)"}
    fid = f"F-{len(store) + 1:04d}"
    store[fid] = {"name": name, "folder": folder, "label": label, "owner": user}
    return 201, {"file_id": fid, "folder": folder, "label": label}


links = {}


def create_link(fid, kind, clock):
    lab = store[fid]["label"]
    if kind == "anonymous" and lab != "Public":
        return 403, {"error": f"anonymous links allowed for Public files only; file is {lab} (SR-20)"}
    if lab in ("Confidential", "Restricted"):
        return 403, {"error": f"{lab} files are shareable only with {ROOM} members (SR-20)"}
    lid = f"L-{len(links) + 1:03d}"
    exp = clock + dt.timedelta(hours=24) if lab == "Internal" else None
    links[lid] = {"file": fid, "expires_at": exp, "revoked_at": None}
    return 201, {"link_id": lid, "kind": kind, "expires_at": exp.isoformat() if exp else None}


def open_link(lid, clock):
    l = links[lid]
    if l["revoked_at"] and clock >= l["revoked_at"]:
        return 403, {"error": "link revoked"}
    if l["expires_at"] and clock >= l["expires_at"]:
        return 403, {"error": "link expired"}
    return 200, {"file": l["file"]}


t0 = dt.datetime(2026, 12, 10, 2, 18, tzinfo=dt.timezone(dt.timedelta(hours=2)))   # simulated clock (scenario 02:18)
steps = []
def step(desc, res):
    steps.append(f"{desc}\n   -> HTTP {res[0]}  {json.dumps(res[1], ensure_ascii=False)}")

step("1) Paramedic uploads injury photo to 01_Medical_Triage WITHOUT a label",
     upload("paramedic.u2231", "01_Medical_Triage", "injury_TR-0001.jpg"))
step("2) Paramedic uploads injury photo to 01_Medical_Triage labelled 'Internal'",
     upload("paramedic.u2231", "01_Medical_Triage", "injury_TR-0001.jpg", "Internal"))
step("3) Paramedic uploads injury photo to 01_Medical_Triage labelled 'Restricted'",
     upload("paramedic.u2231", "01_Medical_Triage", "injury_TR-0001.jpg", "Restricted"))
step("4) Civil Defense uploads drone map to 02_Hazard_&_Drone_Maps labelled 'Confidential'",
     upload("civdef.u0412", "02_Hazard_&_Drone_Maps", "thermal_map_0225.jpg", "Confidential"))
step("5) Red Crescent uploads shelter roster to 03_Shelter_&_Logistics labelled 'Internal'",
     upload("redcrescent.sup07", "03_Shelter_&_Logistics", "shelter_roster.pdf", "Internal"))
step("6) Anonymous public link requested for the Confidential drone map (F-0002)",
     create_link("F-0002", "anonymous", t0))
step("7) Authenticated link requested for the Internal shelter roster (F-0003)",
     create_link("F-0003", "authenticated", t0))
step("8) Link L-001 opened at T+23h59m", open_link("L-001", t0 + dt.timedelta(hours=23, minutes=59)))
step("9) Link L-001 opened at T+24h00m", open_link("L-001", t0 + dt.timedelta(hours=24)))
code, l2 = create_link("F-0003", "authenticated", t0)
step("10) Second authenticated link L-002 opened at T+5m00s (before revocation)", open_link("L-002", t0 + dt.timedelta(minutes=5)))
links["L-002"]["revoked_at"] = t0 + dt.timedelta(minutes=5, seconds=1)     # owner revokes at T+5m01s
step("11) Owner revokes L-002 at T+5m01s; link opened at T+5m02s (limit: 60 s)", open_link("L-002", t0 + dt.timedelta(minutes=5, seconds=2)))
out(f"SR-07 / SR-22 / SR-20  Scenario walkthrough — {ROOM} (simulated clock)", "\n".join(steps))

# TTL closure (SR-06)
room = {"id": ROOM, "ttl_hours": 72, "opened": t0,
        "members": {"paramedic.u2231": "active", "civdef.u0412": "active", "volunteer.rc0915": "active"},
        "links": ["L-001", "L-002"], "storage": "hot"}


def ttl_scheduler(room, clock):
    events = []
    if clock >= room["opened"] + dt.timedelta(hours=room["ttl_hours"]):
        for u in room["members"]:
            room["members"][u] = "suspended" if u.startswith("volunteer") else "revoked"
            events.append(f"token revoked: {u}")
        for lid in room["links"]:
            links[lid]["revoked_at"] = clock
            events.append(f"share link revoked: {lid}")
        room["storage"] = "cold (read-only), file keys re-wrapped under archive key"
        events.append(f"room storage -> {room['storage']}")
    return events


def api_call(room, user, clock):
    st = room["members"].get(user)
    return (200, {"status": "ok"}) if st == "active" else (403, {"error": f"account {st}"})


clock_b = t0 + dt.timedelta(hours=71, minutes=59)
ev_b = ttl_scheduler(room, clock_b)
r_b = api_call(room, "civdef.u0412", clock_b)
clock_a = t0 + dt.timedelta(hours=72)
ev_a = ttl_scheduler(room, clock_a)
r_a = api_call(room, "civdef.u0412", clock_a)
out("SR-06  TTL expiry (simulated clock, TTL = 72 h)",
    f"T+71h59m scheduler events: {ev_b or 'none'};  API call by civdef.u0412 -> HTTP {r_b[0]}\n"
    f"T+72h00m scheduler events:\n   " + "\n   ".join(ev_a) +
    f"\nmember states: {json.dumps(room['members'])}\nAPI call by civdef.u0412 -> HTTP {r_a[0]} {json.dumps(r_a[1])}")

# ---------------------------------------------------------------- SR-23
OWNERS = {"F-0002": "civdef.director", "F-0003": "redcrescent.sup07"}
audit = []
pending = {}


def reclassify(fid, actor, new_label, justification, clock):
    if OWNERS.get(fid) != actor:
        return 403, {"error": f"only the Data Owner ({OWNERS.get(fid)}) may reclassify {fid}"}
    old = store[fid]["label"]
    if new_label == "Public":
        pending[fid] = (actor, old, new_label, justification)
        return 202, {"status": "pending Crisis Commander approval", "file_id": fid}
    store[fid]["label"] = new_label
    entry = {"event": "label_changed", "file_id": fid, "old_label": old, "new_label": new_label,
             "actor": actor, "justification": justification, "timestamp": clock.isoformat()}
    audit.append(entry)
    return 200, entry


def approve(fid, commander, clock):
    actor, old, new, just = pending.pop(fid)
    store[fid]["label"] = new
    entry = {"event": "label_changed", "file_id": fid, "old_label": old, "new_label": new,
             "actor": actor, "approved_by": commander, "justification": just, "timestamp": clock.isoformat()}
    audit.append(entry)
    return 200, entry


c = now()
s = []
r = reclassify("F-0003", "police.u1180", "Restricted", "-", c)
s.append(f"a) Police officer (not owner) changes label of shelter roster F-0003\n   -> HTTP {r[0]} {json.dumps(r[1])}")
r = reclassify("F-0003", "redcrescent.sup07", "Restricted", "Roster found to contain injured persons' names", c)
s.append(f"b) Data Owner upgrades F-0003 Internal -> Restricted\n   -> HTTP {r[0]}")
r = reclassify("F-0002", "civdef.director", "Public", "Release evacuation map to citizens", c)
s.append(f"c) Data Owner requests downgrade of drone map F-0002 Confidential -> Public\n   -> HTTP {r[0]} {json.dumps(r[1])}")
r = approve("F-0002", "commander.u0003", c)
s.append(f"d) Crisis Commander approves the downgrade\n   -> HTTP {r[0]}")
s.append("Audit log entries written (SR-15):\n" + "\n".join(json.dumps(a, ensure_ascii=False) for a in audit))
out("SR-23  Controlled reclassification", "\n".join(s))

# ---------------------------------------------------------------- SR-26
yy, xx = np.mgrid[0:512, 0:768]                         # synthetic photo-like scene
base = np.zeros((512, 768, 3), np.uint8)
base[..., 2] = np.clip(90 + 80 * np.exp(-((xx - 300) ** 2 + (yy - 260) ** 2) / 30000) + 20 * np.sin(xx / 23), 0, 255)
base[..., 1] = np.clip(70 + 60 * np.exp(-((xx - 500) ** 2 + (yy - 200) ** 2) / 20000) + 15 * np.cos(yy / 17), 0, 255)
base[..., 0] = np.clip(60 + 40 * np.sin((xx + yy) / 60), 0, 255)
base = np.clip(base.astype(int) + np.random.default_rng(3).normal(0, 4, base.shape), 0, 255).astype(np.uint8)
img = Image.fromarray(cv2.cvtColor(base, cv2.COLOR_BGR2RGB))
dr = ImageDraw.Draw(img)
viewer, room_code, t = "u2231", "R09", now()
banner = f"RESTRICTED - {viewer} - {t.strftime('%Y-%m-%d %H:%M')}"
dr.rectangle([0, 0, 768, 28], fill=(150, 20, 20))
dr.text((10, 8), banner, fill=(255, 255, 255))            # overt, visible banner
bgr = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)

# covert payload: viewer ID (5 B) + room (3 B) + timestamp in minutes since epoch (4 B) = 96 bits,
# repeated 5x and decoded by majority vote to survive JPEG re-compression
minutes = int(t.timestamp() // 60)
core = f"{viewer}{room_code}".encode() + struct.pack(">I", minutes)
REP, SCALES = 5, [0, 48, 48]
enc = WatermarkEncoder()
enc.set_watermark("bytes", core * REP)
wm = enc.encode(bgr, "dwtDctSvd", scales=SCALES)
cv2.imwrite(f"{d}/restricted_original.png", bgr)
cv2.imwrite(f"{d}/restricted_download.png", wm)


def extract(img):
    dec = WatermarkDecoder("bytes", len(core) * REP * 8)
    bits = np.unpackbits(np.frombuffer(dec.decode(img, "dwtDctSvd", scales=SCALES), np.uint8))
    maj = (bits.reshape(REP, len(core) * 8).sum(0) > REP / 2).astype(np.uint8)
    raw = np.packbits(maj).tobytes()
    who, room = raw[:5].decode(errors="replace"), raw[5:8].decode(errors="replace")
    when = dt.datetime.fromtimestamp(struct.unpack(">I", raw[8:12])[0] * 60, dt.timezone(dt.timedelta(hours=2)))
    return raw == core, who, room, when


res = []
for label, img_ in [("PNG as downloaded", wm)] + [
        (f"JPEG re-compressed q={q}", cv2.imdecode(cv2.imencode(".jpg", wm, [cv2.IMWRITE_JPEG_QUALITY, q])[1], 1))
        for q in (90, 75)]:
    ok, who, room, when = extract(img_)
    res.append(f"{label:26s} -> viewer={who} room={room} time={when.strftime('%Y-%m-%d %H:%M')}  match={ok}")
out("SR-26  Overt banner + covert forensic watermark",
    f"visible banner      : {banner}\nembedded (hidden)   : viewer={viewer} room={room_code} time={t.strftime('%Y-%m-%d %H:%M')}\n"
    f"image change        : PSNR {cv2.PSNR(bgr, wm):.1f} dB vs. un-watermarked copy (no visible difference side by side)\n"
    + "\n".join(res))

with open(os.path.join(OUT, "demo_output.txt"), "w", encoding="utf-8") as f:
    f.write(f"AlexNidaa Role 2 demo — run at {now().isoformat()} — synthetic data only\n")
    f.write("\n".join(log_lines))
