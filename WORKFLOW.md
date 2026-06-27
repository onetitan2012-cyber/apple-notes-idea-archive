# Apple Notes Refresh Workflow

This file is the project workflow for refreshing a private Apple Notes Idea Archive.

## Trigger

The phrases `更新创意档案` and `刷新 Apple Notes 创意档案` mean: run this workflow without asking the user to restate the setup.

## Privacy Boundary

- Keep all note bodies and raw exports local.
- Do not commit, push, publish, or quote private note contents.
- Do not bypass macOS privacy controls.
- Never replace `private_export/live` after a partial or failed run.

## Notes Access Method

Apple Notes access depends on macOS Automation permissions. Start with a read-only sanity check:

Start with:

```bash
osascript -e 'tell application "Notes" to get count of notes'
```

If this fails, report the exact error and preserve the current live archive.

On some Macs, Python or shell wrappers that indirectly launch `osascript` may fail with macOS Automation or `hiservices` errors. In that case, use direct agent-initiated `osascript -e` calls, keep outputs local, and stop rather than replacing a previous successful live archive after a partial export.

## Refresh Contract

1. Create `private_export/run-YYYY-MM-DD`.
2. Export note fields and bodies through direct `osascript -e` calls.
3. Normalize output to UTF-8 and remove tabs, newlines, and control characters from TSV fields.
4. Run `scripts/build_archive.py` against the staged directory.
5. Generate `weekly_update_report.md` by comparing the staged metadata with `private_export/live/metadata_with_tags.tsv`.
6. Verify all required files before promotion.
7. Promote the staged directory to `private_export/live` only after verification succeeds.

## Required Outputs

- `summary.md`
- `creative_timeline.md`
- `project_priority.md`
- `prompt_template_index.md`
- `publishable_series.md`
- `idea_inventory.md`
- `high_value_candidates.md`
- `metadata_with_tags.tsv`
- `weekly_update_report.md`
- `creative_archive_mobile.html`
- `creative_archive_mobile_YYYYMMDD.html`

## HTML Naming Rule

Every successful refresh must produce a dated HTML copy whose filename ends with an underscore plus the 8-digit generation date:

```text
creative_archive_mobile_YYYYMMDD.html
```

For example, a refresh generated on 2026-06-27 must include:

```text
creative_archive_mobile_20260627.html
```

Keep `creative_archive_mobile.html` as the stable live entry, but use the dated file when sharing or archiving a specific generated version.

## Completion Check

A successful run must confirm:

- exported note count equals cleaned note count;
- `weekly_update_report.md` exists and contains current counts;
- `creative_archive_mobile.html` exists and is non-empty;
- `creative_archive_mobile_YYYYMMDD.html` exists and is non-empty;
- HTML uses internal navigation and contains no direct Markdown file links;
- the previous live archive remains recoverable.

Partial `metadata.tsv`, generated AppleScript files, or individual note HTML files do not count as success.
