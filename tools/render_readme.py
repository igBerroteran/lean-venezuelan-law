"""Render README.md (EN) and README.es.md (ES) from results/counts.json."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COUNTS = ROOT / "results" / "counts.json"


def main() -> None:
    c = json.loads(COUNTS.read_text(encoding="utf-8"))
    const = c["constitution"]
    gaz = c["gazettes"]
    vals = {
        "snapshot_date": c["snapshot_date"],
        "lean_toolchain": c["lean_toolchain"],
        "const_articles": const["articles"],
        "const_refs": const["internal_refs"],
        "const_resolved": const["resolved"],
        "const_dangling": const["dangling"],
        "total_gazette_rows": gaz["total_gazette_rows"],
        "unique_numeric_gazettes": gaz["unique_numeric_gazettes"],
        "date_from": gaz["date_from"],
        "date_to": gaz["date_to"],
        "unpublished_extraordinary_gaps": gaz["unpublished_extraordinary_gaps"],
        "unpublished_extraordinary_total": gaz["unpublished_extraordinary_total"],
        "refs_total": gaz["refs_total"],
        "refs_resolved": gaz["refs_resolved"],
        "refs_to_unpublished_extraordinary": gaz["refs_to_unpublished_extraordinary"],
        "refs_to_future_date": gaz["refs_to_future_date"],
        "refs_missing_since_1999": gaz["refs_missing_since_1999"],
        "refs_pre_1999": gaz["refs_pre_1999"],
    }
    for tpl, out in (("README.template.md", "README.md"), ("README.es.template.md", "README.es.md")):
        text = (ROOT / "tools" / tpl).read_text(encoding="utf-8").format(**vals)
        (ROOT / out).write_text(text, encoding="utf-8")
        print(f"[render] {out} written")


if __name__ == "__main__":
    main()
