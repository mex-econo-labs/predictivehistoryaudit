#!/usr/bin/env python3
"""Merge the 2026-10-24 cycle into briefing-data.json."""
import json, os, sys

BASE = "/home/dev/predictive_history/analysis"
NEW = os.path.join(BASE, "_new")
TARGET = os.path.join(BASE, "briefing-data.json")
SEP = " || "

def load(name):
    with open(os.path.join(NEW, name), encoding="utf-8") as f:
        return json.load(f)

d = json.load(open(TARGET, encoding="utf-8"))

# --- sanity: do not double-apply ---
if d.get("briefing_date") == "2026-10-24":
    sys.exit("ERROR: briefing_date already 2026-10-24 — refusing to re-apply.")
existing_1024 = [e for e in d["daily_entries"] if e.get("date") == "2026-10-24"]
if existing_1024:
    sys.exit("ERROR: %d entries already dated 2026-10-24 — refusing." % len(existing_1024))

prev_entry_count = len(d["daily_entries"])

# --- 1. daily entries, newest first ---
order = ["e1_iran.json", "e2_ground.json", "e3_gulf.json", "e4_ru.json",
         "e5_latam.json", "e6_china.json", "e7_dprk.json", "e8_econ.json"]
new_entries = []
for fn in order:
    e = load(fn)
    e.pop("prediction_impact_refs", None)   # not part of the schema
    assert e["date"] == "2026-10-24", fn
    for k in ("theatre", "tag", "headline", "summary", "details",
              "prediction_impact", "tags", "source"):
        assert k in e and e[k], "%s missing %s" % (fn, k)
    new_entries.append(e)
d["daily_entries"] = new_entries + d["daily_entries"]

# --- 2. theatres: prepend status_label, keep status ---
th = load("theatres.json")
for t in d["theatres"]:
    if t["name"] in th:
        patch = th[t["name"]]
        t["status"] = patch["status"]
        t["status_label"] = patch["prefix"] + SEP + t["status_label"]
    else:
        sys.exit("ERROR: unmatched theatre %r" % t["name"])

# --- 3. metrics: prepend value and change, set as_of/colour ---
mt = load("metrics.json")
seen = set()
for m in d["metrics"]:
    if m["name"] not in mt:
        sys.exit("ERROR: unmatched metric %r" % m["name"])
    patch = mt[m["name"]]
    seen.add(m["name"])
    m["value"] = patch["value"] + SEP + m["value"]
    m["change"] = patch["change"] + SEP + m["change"]
    m["change_color"] = patch["change_color"]
    m["as_of"] = patch.get("as_of", "2026-10-24")
missing = set(mt) - seen
if missing:
    sys.exit("ERROR: metric patches unused: %s" % sorted(missing))

# --- 4. ground invasion tracker: replace wholesale ---
d["ground_invasion_tracker"] = load("tracker.json")

# --- 5. header dates ---
d["briefing_date"] = "2026-10-24"

json.dump(d, open(TARGET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# --- verify round trip ---
chk = json.load(open(TARGET, encoding="utf-8"))
assert chk["briefing_date"] == "2026-10-24"
assert len(chk["daily_entries"]) == prev_entry_count + 8
assert chk["ground_invasion_tracker"]["last_updated"] == "2026-10-24"
assert chk["ground_invasion_tracker"]["status"] == "no_ground_troops"
print("OK briefing_date=%s entries=%d (+8) theatres=%d metrics=%d" % (
    chk["briefing_date"], len(chk["daily_entries"]),
    len(chk["theatres"]), len(chk["metrics"])))
print("top entry tags:", [e["tag"] for e in chk["daily_entries"][:8]])
print("tracker keys:", list(chk["ground_invasion_tracker"].keys()))
