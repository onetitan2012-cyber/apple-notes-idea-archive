# Output Contract

Use this contract when packaging an Apple Notes creative archive.

## Required Files

- `metadata.tsv`: raw export metadata and note file names.
- `metadata_with_tags.tsv`: enriched metadata with date tags, snippets, classification, maturity, and asset value.
- `notes_plain.md`: cleaned plain-text notes.
- `summary.md`: concise synthesis and category counts.
- `creative_timeline.md`: year/month distribution and turning points.
- `idea_inventory.md`: structured row-by-row idea inventory.
- `high_value_candidates.md`: curated candidates worth productizing, publishing, or turning into templates.
- `creative_archive_mobile.html`: phone-first HTML reader with search and collapsible sections.

## Privacy Defaults

Do not highlight these in summary cards:

- passwords, tokens, serial numbers
- private phone numbers and addresses
- medical details
- full administrative case details
- private download links

Keep these in raw exports and full inventories only when the user has authorized local processing.

## Date Fields

- `creative_year`: four-digit year
- `creative_month`: two-digit month
- `creative_quarter`: `Q1`, `Q2`, `Q3`, or `Q4`
- `creative_date_tag`: `YYYY-MM`

Use creation date for these fields unless the user explicitly requests modification-date tagging.
