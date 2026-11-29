# Remaking Minneapolis / Old Twin Cities Map

Interactive historic Twin Cities map project. Working data lives under `data/working/`; Larry Millett LTC Excel files are an **immutable** archive (not in this repo — see project store `internal/source-data/`).

## Working data (architect / construction enrichment)

See **[data/working/README.md](data/working/README.md)** for columns, coverage, and how to continue enrichment.

```bash
pip install -r requirements.txt
# Point at archive xlsx if needed:
# export MILLETT_MPLS_XLSX=... MILLETT_STP_XLSX=...
python3 scripts/extract_working.py
python3 scripts/apply_enrichment.py
```

Excel export for spreadsheet use: `data/working/exports/twin-cities-working-enriched.xlsx`
