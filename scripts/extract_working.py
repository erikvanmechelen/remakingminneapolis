#!/usr/bin/env python3
"""Extract editable working CSVs from immutable Millett LTC archive workbooks.

Does NOT modify the archive xlsx files. Reads them read-only and writes
machine-readable CSVs under data/working/.

Default archive paths (override with env):
  MILLETT_MPLS_XLSX
  MILLETT_STP_XLSX
"""

from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

from openpyxl import load_workbook

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MPLS = Path(
    "/cursor/stores/bc-c954595d-a036-4731-ab03-70d748906e93/"
    "internal/source-data/Larry-Millett_MPLSLTCFINAL.xlsx"
)
DEFAULT_STP = Path(
    "/cursor/stores/bc-c954595d-a036-4731-ab03-70d748906e93/"
    "internal/source-data/Larry-Millett_STPAULLTCFINAL.xlsx"
)

# Canonical working columns (archive name variants normalized)
ARCHIVE_FIELDS = [
    "Building/Structure",
    "Address",
    "Dates",
    "Architect/Builder",
    "Style/Description",
    "Info/Image Sources",
    "Notes",
    "Image Date",
]

ENRICHMENT_FIELDS = [
    "Architect (enriched)",
    "Construction records",
    "Construction record URLs",
    "Record source notes",
    "Enrichment status",
]

META_FIELDS = [
    "working_id",
    "city",
    "category",
    "archive_row_index",
    "provenance",
]


def _cell(row: tuple, idx: int):
    if idx >= len(row):
        return None
    val = row[idx]
    if val is None:
        return ""
    if isinstance(val, str):
        return val.strip()
    return str(val).strip()


def _image_date(row: tuple) -> str:
    # Archive sheets place Image Date around col index 9 or 10 (0-based).
    for idx in (9, 10, 8):
        text = _cell(row, idx)
        if text:
            return text
    return ""


def extract_workbook(path: Path, city: str) -> list[dict]:
    if not path.exists():
        raise FileNotFoundError(f"Archive workbook not found: {path}")

    wb = load_workbook(path, read_only=True, data_only=True)
    rows_out: list[dict] = []
    seq = 0

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                continue  # header
            if i == 1:
                continue  # blank spacer row in Millett sheets
            name = _cell(row, 0)
            address = _cell(row, 1)
            dates = _cell(row, 2)
            architect = _cell(row, 3)
            style = _cell(row, 4)
            sources = _cell(row, 5)
            notes = _cell(row, 6)
            image_date = _image_date(row)

            if not any([name, address, dates, architect, style, sources, notes]):
                continue

            seq += 1
            city_slug = "mpls" if city == "Minneapolis" else "stp"
            working_id = f"{city_slug}-{sheet_name[:12].lower().replace(' ', '-')}-{seq:04d}"

            rec = {
                "working_id": working_id,
                "city": city,
                "category": sheet_name,
                "archive_row_index": i + 1,  # 1-based Excel row
                "provenance": "millett-archive",
                "Building/Structure": name,
                "Address": address,
                "Dates": dates,
                "Architect/Builder": architect,
                "Style/Description": style,
                "Info/Image Sources": sources,
                "Notes": notes,
                "Image Date": image_date,
                "Architect (enriched)": "",
                "Construction records": "",
                "Construction record URLs": "",
                "Record source notes": "",
                "Enrichment status": "not-researched",
            }
            rows_out.append(rec)

    wb.close()
    return rows_out


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = META_FIELDS + ARCHIVE_FIELDS + ENRICHMENT_FIELDS
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def main() -> int:
    mpls_path = Path(os.environ.get("MILLETT_MPLS_XLSX", DEFAULT_MPLS))
    stp_path = Path(os.environ.get("MILLETT_STP_XLSX", DEFAULT_STP))
    out_dir = Path(os.environ.get("WORKING_OUT_DIR", REPO_ROOT / "data" / "working"))

    print(f"Reading Minneapolis archive: {mpls_path}", file=sys.stderr)
    mpls = extract_workbook(mpls_path, "Minneapolis")
    print(f"  -> {len(mpls)} rows", file=sys.stderr)

    print(f"Reading St. Paul archive: {stp_path}", file=sys.stderr)
    stp = extract_workbook(stp_path, "St. Paul")
    print(f"  -> {len(stp)} rows", file=sys.stderr)

    write_csv(out_dir / "minneapolis-working.csv", mpls)
    write_csv(out_dir / "st-paul-working.csv", stp)
    write_csv(out_dir / "twin-cities-working.csv", mpls + stp)

    # Per-category slices for Minneapolis (prototype city)
    by_cat: dict[str, list[dict]] = {}
    for row in mpls:
        by_cat.setdefault(row["category"], []).append(row)
    cat_dir = out_dir / "minneapolis-by-category"
    for category, rows in by_cat.items():
        safe = category.replace("/", "-").replace('"', "").replace(" ", "-")
        write_csv(cat_dir / f"{safe}.csv", rows)

    print(f"Wrote working CSVs under {out_dir}", file=sys.stderr)
    print(f"Total rows: {len(mpls) + len(stp)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
