"""Re-run the specialty classification and cover-page jury backfill without re-reading the faculty sites.

Use it after theses-fmpm-specialites.csv changed (new cover pages, manual checks):
  python pipeline/scripts/reclassify.py
  python pipeline/scripts/build_charts.py
Same output format as update_theses.py; lastFetched is kept (the sources were not re-read),
and status.json is updated so dataChangedAt and specialiteSources never drift.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from specialites import classify_all  # noqa: E402

here = Path(__file__).resolve().parent.parent
default_json = (here / "json/file.json") if (here / "json").is_dir() else (here.parent / "these2/data/theses.json")
path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_json
doc = json.loads(path.read_text("utf-8"))
before = json.dumps(doc["data"], ensure_ascii=False, sort_keys=True)
sources = classify_all(doc["data"])
if json.dumps(doc["data"], ensure_ascii=False, sort_keys=True) == before:
    print(f"no change: {path}")
else:
    path.write_text(json.dumps(doc, ensure_ascii=False), "utf-8")
    status_path = path.parent / "status.json"
    old_status = json.loads(status_path.read_text("utf-8")) if status_path.exists() else {}
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    old_status.update({
        "dataChangedAt": now_iso,
        "changed": True,
        "theses": len(doc["data"]),
        "specialiteSources": dict(sources),
    })
    old_status.setdefault("checkedAt", now_iso)
    status_path.write_text(json.dumps(old_status, ensure_ascii=False, indent=1), "utf-8")
    print(f"wrote {path} (+ {status_path.name}): {len(doc['data'])} theses · {dict(sources)}")
