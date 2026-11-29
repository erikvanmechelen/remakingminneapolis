#!/usr/bin/env python3
"""Apply open-source enrichment records onto working CSVs and export optional XLSX.

Reads:
  data/working/twin-cities-working.csv (or regenerates via extract if missing)
  data/working/enrichment/enrichments.json

Writes:
  data/working/*.csv (updated)
  data/working/exports/twin-cities-working-enriched.xlsx
  data/working/enrichment/coverage-summary.json
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKING = REPO_ROOT / "data" / "working"
ENRICHMENT_PATH = WORKING / "enrichment" / "enrichments.json"

FIELDNAMES = [
    "working_id",
    "city",
    "category",
    "archive_row_index",
    "provenance",
    "Building/Structure",
    "Address",
    "Dates",
    "Architect/Builder",
    "Style/Description",
    "Info/Image Sources",
    "Notes",
    "Image Date",
    "Architect (enriched)",
    "Construction records",
    "Construction record URLs",
    "Record source notes",
    "Enrichment status",
]

ENRICH_COLS = [
    "Architect (enriched)",
    "Construction records",
    "Construction record URLs",
    "Record source notes",
    "Enrichment status",
]


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def archive_key(row: dict) -> str:
    return f"{row['city']}|{row['category']}|{norm(row['Building/Structure'])}"


def load_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in FIELDNAMES})


def main() -> int:
    combined_path = WORKING / "twin-cities-working.csv"
    if not combined_path.exists():
        print("Missing twin-cities-working.csv; run extract_working.py first", file=sys.stderr)
        return 1

    rows = load_csv(combined_path)
    data = json.loads(ENRICHMENT_PATH.read_text(encoding="utf-8"))
    by_key = {norm(k): v for k, v in data["by_archive_key"].items()}

    matched = 0
    for row in rows:
        key = archive_key(row)
        # also try un-normalized exact key as authored
        authored = f"{row['city']}|{row['category']}|{row['Building/Structure']}"
        enrichment = by_key.get(norm(authored)) or by_key.get(key)
        if not enrichment:
            # fuzzy: match on normalized building name within city+category
            for ek, ev in data["by_archive_key"].items():
                parts = ek.split("|", 2)
                if len(parts) != 3:
                    continue
                if (
                    parts[0] == row["city"]
                    and parts[1] == row["category"]
                    and norm(parts[2]) == norm(row["Building/Structure"])
                ):
                    enrichment = ev
                    break
        if enrichment:
            for col in ENRICH_COLS:
                row[col] = enrichment.get(col, "")
            matched += 1

    # Append supplemental Tangletown / working-new rows (idempotent by working_id)
    existing_ids = {r["working_id"] for r in rows}
    added = 0
    for supp in data.get("supplemental_rows", []):
        if supp["working_id"] in existing_ids:
            # refresh enrichment fields if re-run
            for i, row in enumerate(rows):
                if row["working_id"] == supp["working_id"]:
                    rows[i] = {k: supp.get(k, "") for k in FIELDNAMES}
                    break
            continue
        rows.append({k: supp.get(k, "") for k in FIELDNAMES})
        added += 1

    mpls = [r for r in rows if r["city"] == "Minneapolis"]
    stp = [r for r in rows if r["city"] == "St. Paul"]

    write_csv(WORKING / "twin-cities-working.csv", rows)
    write_csv(WORKING / "minneapolis-working.csv", mpls)
    write_csv(WORKING / "st-paul-working.csv", stp)

    # Per-category Minneapolis refresh
    cat_dir = WORKING / "minneapolis-by-category"
    by_cat: dict[str, list[dict]] = {}
    for row in mpls:
        by_cat.setdefault(row["category"], []).append(row)
    for category, cat_rows in by_cat.items():
        safe = category.replace("/", "-").replace('"', "").replace(" ", "-")
        write_csv(cat_dir / f"{safe}.csv", cat_rows)

    # Coverage summary
    status_counts = Counter(r.get("Enrichment status") or "not-researched" for r in rows)
    researched = sum(status_counts[s] for s in ("found", "partial", "not-found", "needs-review"))
    blank_arch = sum(
        1
        for r in rows
        if not (r.get("Architect/Builder") or "").strip()
        and r.get("provenance") == "millett-archive"
    )
    blank_arch_filled = sum(
        1
        for r in rows
        if r.get("provenance") == "millett-archive"
        and not (r.get("Architect/Builder") or "").strip()
        and (r.get("Architect (enriched)") or "").strip()
        and r.get("Enrichment status") in {"found", "partial", "needs-review"}
    )
    summary = {
        "total_rows": len(rows),
        "minneapolis_rows": len(mpls),
        "st_paul_rows": len(stp),
        "archive_rows_matched_this_pass": matched,
        "supplemental_rows_added_or_refreshed": len(data.get("supplemental_rows", [])),
        "supplemental_rows_newly_appended": added,
        "enrichment_status_counts": dict(status_counts),
        "researched_rows": researched,
        "researched_pct_of_total": round(100.0 * researched / len(rows), 2) if rows else 0,
        "millett_blank_architect_builder_count": blank_arch,
        "millett_blank_architect_with_enriched_name": blank_arch_filled,
        "pass_notes": data.get("_meta", {}),
    }
    summary_path = WORKING / "enrichment" / "coverage-summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    # Optional Excel export for Erik
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font

        wb = Workbook()
        # Overview sheet
        ws0 = wb.active
        ws0.title = "README"
        ws0["A1"] = "Remaking Minneapolis / Old Twin Cities Map — working enrichment workbook"
        ws0["A1"].font = Font(bold=True)
        ws0["A3"] = (
            "Immutable Millett archive xlsx files are NOT modified. "
            "This export is the editable working copy with enrichment columns."
        )
        ws0["A4"] = (
            "Enrichment status values: found | partial | not-found | needs-review | not-researched"
        )
        ws0["A5"] = f"Total rows: {len(rows)} | Researched this pass: {researched} ({summary['researched_pct_of_total']}%)"
        ws0["A6"] = "See data/working/README.md in the repo for the repeatable process."

        def add_sheet(title: str, sheet_rows: list[dict]) -> None:
            ws = wb.create_sheet(title[:31])
            ws.append(FIELDNAMES)
            for cell in ws[1]:
                cell.font = Font(bold=True)
            for row in sheet_rows:
                ws.append([row.get(k, "") for k in FIELDNAMES])

        add_sheet("All", rows)
        add_sheet("Minneapolis", mpls)
        add_sheet("StPaul", stp)
        add_sheet(
            "EnrichedOnly",
            [r for r in rows if r.get("Enrichment status") not in ("", "not-researched")],
        )
        add_sheet(
            "TangletownPriority",
            [
                r
                for r in rows
                if r.get("provenance") == "working-new"
                or "Washburn" in (r.get("Building/Structure") or "")
                or "St. John's English" in (r.get("Building/Structure") or "")
            ],
        )

        export_path = WORKING / "exports" / "twin-cities-working-enriched.xlsx"
        export_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(export_path)
        print(f"Wrote Excel export: {export_path}", file=sys.stderr)
    except Exception as exc:  # noqa: BLE001
        print(f"Excel export skipped/failed: {exc}", file=sys.stderr)

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
