# Working dataset — architect & construction enrichment

Editable working copy of Larry Millett LTC rows for Minneapolis and St. Paul, plus Tangletown prototype sites that are **not** in the Millett archive.

## Immutable archive (do not edit)

These live in the project store, not this repo:

- `internal/source-data/Larry-Millett_MPLSLTCFINAL.xlsx`
- `internal/source-data/Larry-Millett_STPAULLTCFINAL.xlsx`

Agents/scripts must only **read** them.

## What this folder contains

| Path | Purpose |
| --- | --- |
| `twin-cities-working.csv` | All cities, all categories, enrichment columns |
| `minneapolis-working.csv` / `st-paul-working.csv` | Per-city slices |
| `minneapolis-by-category/*.csv` | Minneapolis per Millett tab |
| `enrichment/enrichments.json` | Hand-researched open-source fills (this pass) |
| `enrichment/coverage-summary.json` | Counts / % after last apply |
| `exports/twin-cities-working-enriched.xlsx` | Excel workbook for Erik |

### Columns

**From archive (kept):** Building/Structure · Address · Dates · Architect/Builder · Style/Description · Info/Image Sources · Notes · Image Date

**Meta:** `working_id` · `city` · `category` · `archive_row_index` · `provenance` (`millett-archive` or `working-new`)

**Enrichment (new):**

| Column | Meaning |
| --- | --- |
| `Architect (enriched)` | Architect/engineer/builder from open sources (may confirm or extend archive) |
| `Construction records` | Short factual construction / permit / chronology notes |
| `Construction record URLs` | Pipe-separated citation URLs |
| `Record source notes` | Provenance caveats / conflicts |
| `Enrichment status` | `found` · `partial` · `not-found` · `needs-review` · `not-researched` |

## How enrichment was done (this pass)

1. Extracted every non-empty archive row from both cities / all 17 tabs into CSV (no images copied).
2. Prioritized **Tangletown** prototype sites (added as `working-new` because they are absent from Millett LTC).
3. Added a **cross-category sample** (mills, bridge, exposition, Gateway pavilion, cave, churches, St. Paul capitols) using open sources only: City of Minneapolis landmarks, NRHP/HABS, MNHS/MNopedia, Minneapolis Park Board, Minneapolis Historical, HCL digital collections, UMN finding aids, etc.
4. Preferentially filled rows where archive `Architect/Builder` was blank **when** a quick open source named an architect or clear construction agent.
5. Did **not** invent names. If sources conflict (e.g. Washburn A Mill designer vs HABS “Architect: Unknown”), that is noted in `Record source notes`.

Full citywide exhaustive research is **out of scope** for this pass — see `enrichment/coverage-summary.json` for %.

## How to continue (repeatable)

```bash
# Optional: point at archive xlsx if paths differ
export MILLETT_MPLS_XLSX=/path/to/Larry-Millett_MPLSLTCFINAL.xlsx
export MILLETT_STP_XLSX=/path/to/Larry-Millett_STPAULLTCFINAL.xlsx

python3 scripts/extract_working.py
# Edit data/working/enrichment/enrichments.json (add by_archive_key or supplemental_rows)
python3 scripts/apply_enrichment.py
```

### Adding a new enrichment

In `enrichment/enrichments.json`:

- **Archive row:** key = `City|Category|Exact Building/Structure name` (whitespace normalized on apply).
- **New site not in Millett:** add an object under `supplemental_rows` with a stable `working_id` and `provenance: working-new`.

Allowed `Enrichment status` values only: `found` / `partial` / `not-found` / `needs-review`.

### Suggested next sources

- [Minneapolis Building Permit Index Cards (HCL)](https://digitalcollections.hclib.org/digital/collection/PermitCards)
- City Historic Property Permits Dashboard
- Chronicling America / MNHS open newspapers for cornerstone / contractor notices
- Wikimedia Commons + Wikipedia only as leads — prefer primary/municipal/NRHP URLs in citations

## Tangletown note

Millett Minneapolis LTC has **no** Washburn Park water tower, Washburn High, Justice Page / Ramsey, or Tangletown St. John’s rows. Washburn hits in the archive are downtown mills / family houses. Prototype sites are therefore `working-new` supplemental rows in this working set.
