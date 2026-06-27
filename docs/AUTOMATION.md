# Automation

Apple Notes Idea Archive is designed to be refreshed regularly. For small and medium note libraries, the recommended strategy is full refresh plus a change report.

## Recommended Schedule

Run once per week, for example every Sunday night.

```bash
python3 scripts/update_archive.py
```

By default this writes real Apple Notes data into:

```text
private_export/live/
```

That directory is ignored by Git because Apple Notes can contain private data.

## What the Refresh Does

The update script:

1. Keeps a snapshot of the previous `metadata_with_tags.tsv`.
2. Exports all Apple Notes again.
3. Rebuilds Markdown and HTML outputs.
4. Writes `weekly_update_report.md`.

The report includes:

- new notes
- changed notes
- removed or no-longer-matching notes
- category changes
- asset-value changes
- new high-value candidates

## Output Files

After each run, inspect:

```text
private_export/live/weekly_update_report.md
private_export/live/creative_archive_mobile.html
private_export/live/creative_archive_mobile_YYYYMMDD.html
private_export/live/summary.md
private_export/live/idea_inventory.md
private_export/live/high_value_candidates.md
```

## Privacy

Do not commit `private_export/`, `notes_export*/`, or `real_export*/`.

If you want to publish part of an archive, review and redact it manually first. Keep raw note exports local.

## Optional Modes

Refresh only one year:

```bash
python3 scripts/update_archive.py --mode year --year 2026 --export-dir private_export/2026
```

Refresh notes created before a year:

```bash
python3 scripts/update_archive.py --mode before-year --year 2026 --export-dir private_export/before_2026
```

Test with an existing export without reading Apple Notes:

```bash
python3 scripts/update_archive.py --skip-export --export-dir examples/sample_export
```
