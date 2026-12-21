"""Fetch real, public-domain Austin Animal Center cat intakes via Socrata API.

Source: City of Austin, dataset wter-evkm (2013-10-01 to 2025-05-05).
License is read from the dataset metadata at run time and asserted, not assumed.
Only the columns needed for monthly time series are downloaded; no animal
names or found locations are kept.
"""
import json
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

BASE = "https://data.austintexas.gov"
DATASET = "wter-evkm"
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "NineLivesFund-research/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

meta = get_json(f"{BASE}/api/views/{DATASET}")
licence = (meta.get("license") or {}).get("name")
assert licence == "Public Domain", f"Unexpected licence: {licence!r}"
(OUT / "austin_metadata.json").write_text(json.dumps({
    "name": meta.get("name"), "id": DATASET, "licence": licence,
    "licenseId": meta.get("licenseId"), "description": meta.get("description"),
    "landing_page": f"{BASE}/d/{DATASET}",
    "columns": [{"field": c["fieldName"], "name": c["name"]} for c in meta["columns"]],
}, indent=2), encoding="utf-8")

rows, offset, page = [], 0, 50000
while True:
    q = urllib.parse.urlencode({
        "$select": "datetime,intake_type,sex_upon_intake,age_upon_intake",
        "$where": "animal_type='Cat'",
        "$order": "datetime",
        "$limit": page, "$offset": offset,
    })
    batch = get_json(f"{BASE}/resource/{DATASET}.json?{q}")
    rows.extend(batch)
    print(f"offset={offset} rows={len(batch)}")
    if len(batch) < page:
        break
    offset += page

df = pd.DataFrame(rows)
df["datetime"] = pd.to_datetime(df["datetime"])
df = df.sort_values("datetime")
df.to_csv(OUT / "austin_cat_intakes.csv", index=False)
print(f"Saved {len(df):,} cat intakes, {df.datetime.min()} .. {df.datetime.max()}")
print("Licence:", licence)
