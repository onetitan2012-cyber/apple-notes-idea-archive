---
name: apple-notes-idea-archive
description: Export, clean, classify, summarize, and package Apple Notes into Idea Archive, a dated personal idea archive with idea inventories, timelines, high-value candidates, prompt/template extraction, and mobile-friendly HTML. Use when the user asks to analyze Apple Notes, summarize years of notes, extract ideas or inspirations from Notes, build a personal idea archive, add date tags to notes, or turn Notes/Markdown summaries into a readable HTML archive.
---

# Apple Notes Idea Archive

## Overview

Transform Apple Notes into a private creative archive. Prefer a staged workflow: ask for or confirm Notes access, export bounded notes, clean HTML, add creative date tags, classify ideas, produce Markdown summaries, then generate a mobile HTML reader.

## Privacy Rules

- Get explicit user consent before reading Apple Notes.
- Scope exports by date, folder, keyword, or a small sample when possible.
- Write outputs into the current workspace unless the user asks otherwise.
- Do not put passwords, tokens, phone numbers, medical details, full addresses, or private links in public-facing summaries or HTML highlights.
- Keep raw exports separate from curated summaries so the user can inspect or delete them.

## Workflow

1. **Scope**
   - Clarify the date range or folder only if it is ambiguous.
   - Use creation date as the default "creative origin" date.
   - Use modification date only when the user explicitly wants "touched during" a period.

2. **Export**
   - Use `scripts/export_apple_notes.py` to export matching notes.
   - Expect macOS Automation/Notes permission prompts.
   - Export fields: title, folder, creation date, modification date, creative year/month/quarter/date tag, and HTML body.

3. **Clean**
   - Use `scripts/build_archive.py` to convert note HTML to plain Markdown, add snippets, and produce tagged metadata.
   - Preserve the raw `note_*.html` files.

4. **Classify and Summarize**
   - Produce at minimum:
     - `summary.md`: stage-level synthesis and major themes.
     - `creative_timeline.md`: yearly/monthly distribution and turning points.
     - `idea_inventory.md`: structured list with date tag, title, category, maturity, asset value, and snippet.
     - `high_value_candidates.md`: candidates worth productizing, publishing, or turning into templates.
   - Use conservative labels and mark uncertain rows as `待归档` or `碎片`.

5. **Package for Reading**
   - Generate `creative_archive_mobile.html` for phone-first reading.
   - Also generate a dated HTML copy named `creative_archive_mobile_YYYYMMDD.html` for versioned archives.
   - Prefer internal sections and embedded summaries over direct `.md` links because local Safari can render Markdown as garbled text.
   - Add search and collapsible sections for long archives.

6. **Refresh Ongoing Archives**
   - For recurring updates, prefer full refresh plus a change report over fragile note-level incremental sync.
   - Use `scripts/update_archive.py` to export all notes, rebuild Markdown/HTML, and write `weekly_update_report.md`.
   - Keep real recurring outputs under `private_export/live/` or another ignored private directory.
   - Do not auto-publish real archives without an explicit user review step.

7. **Verify**
   - Count exported notes, cleaned notes, candidate cards, and generated sections.
   - Inspect for obvious encoding problems and broken links.

## Date Tags

Use these fields consistently:

- `creative_year`: `YYYY`
- `creative_month`: `MM`
- `creative_quarter`: `Q1` to `Q4`
- `creative_date_tag`: `YYYY-MM`

For Chinese AppleScript date strings, derive tags from the script during export when possible. If deriving from TSV later, parse strings like `2026年5月28日`.

## Classification Heuristics

Use categories that fit the user's corpus. Common defaults:

- `AI视觉/提示词`
- `AI产品/App想法`
- `游戏/IP/内容选题`
- `业务/产品/客户调研`
- `家庭/教育/成长`
- `健康/医疗/身体`
- `生活行政/资料`
- `旅行/地点/文化`
- `个人观点/文章`
- `碎片/待归档`

Maturity labels:

- `碎片`
- `可扩写`
- `可整理`
- `可执行`
- `可发布`
- `可归档`

Asset value labels:

- `高`
- `中`
- `低`
- `业务资产`

## Bundled Scripts

- `scripts/export_apple_notes.py`: exports Apple Notes into a directory with `metadata.tsv` and `note_*.html`.
- `scripts/build_archive.py`: cleans exports, derives tags/snippets/classifications, and writes Markdown plus mobile HTML.
- `scripts/update_archive.py`: refreshes a local archive and writes `weekly_update_report.md` by comparing the previous generated metadata with the latest run.

Run scripts with `python3`. If sandbox restrictions block Notes access or writing outside the workspace, request escalation with a clear explanation.

## Output Naming

Use a range-specific output folder:

- `notes_export_2026/`
- `notes_export_before_2026/`
- `notes_export_2020_2025/`
- `notes_export_sample/`

For a combined archive, write a top-level `creative_archive_index.md`, `creative_archive_mobile.html`, and a dated HTML copy such as `creative_archive_mobile_20260627.html`.
