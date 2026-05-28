# Installation

Apple Notes Idea Archive can be used in two ways:

1. As a Codex skill.
2. As standalone Python scripts.

## Requirements

- macOS with Apple Notes.
- Python 3.9 or newer.
- Permission to let Terminal or Codex automate Notes.

The scripts use only Python standard library modules.

## Codex Skill Install

From the repository root:

```bash
mkdir -p ~/.codex/skills
cp -R skills/apple-notes-idea-archive ~/.codex/skills/
```

Then ask Codex:

```text
Use $apple-notes-idea-archive to export my 2026 Apple Notes and create a mobile HTML idea archive.
```

## Standalone Install

No package install is required.

Run the sample:

```bash
open examples/sample_output/creative_archive_mobile.html
```

Regenerate the sample in a temporary folder:

```bash
cp -R examples/sample_export /tmp/apple-notes-idea-archive-sample
python3 scripts/build_archive.py /tmp/apple-notes-idea-archive-sample --title "创意档案馆 / Idea Archive"
open /tmp/apple-notes-idea-archive-sample/creative_archive_mobile.html
```

Export your own Notes:

```bash
python3 scripts/export_apple_notes.py --mode year --year 2026 --output notes_export_2026
python3 scripts/build_archive.py notes_export_2026 --title "创意档案馆 / Idea Archive"
```

## macOS Permission Prompt

The export script calls AppleScript to read Notes. macOS may show a prompt asking whether Terminal, Codex, or another host app can control Notes.

Choose allow only if you understand that note titles and bodies will be exported locally to the output directory you selected.
