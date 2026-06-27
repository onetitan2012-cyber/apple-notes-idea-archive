# Apple Notes Idea Archive

Turn Apple Notes into a searchable timeline of ideas, projects, and creative assets.

**中文名：创意档案馆**

Apple Notes is where many iPhone and Mac users collect ideas, daily notes, project fragments, prompts, travel plans, reading notes, health reminders, and private observations. This project turns that long-running note stream into a local, dated idea archive.

![Mobile HTML preview](assets/screenshots/mobile-preview.svg)

## What It Does

- Exports Apple Notes locally on macOS.
- Adds date tags such as `2025-12`, `2025-Q4`, and `2025`.
- Cleans Apple Notes HTML into readable Markdown.
- Classifies notes into idea categories.
- Extracts high-value candidates for products, content, prompts, and projects.
- Builds a mobile-friendly HTML reader with search and collapsible sections.
- Ships as both a Codex skill and standalone Python scripts.

## Who It Is For

- People who use Apple Notes as an idea inbox.
- Creators who collect prompts, visual concepts, articles, and project ideas.
- Product builders who want to mine old notes for reusable patterns.
- Anyone who wants a local-first personal knowledge archive without uploading notes to a cloud service.

## Example Output

After processing a notes export, the archive contains:

```text
summary.md
creative_timeline.md
idea_inventory.md
high_value_candidates.md
metadata_with_tags.tsv
notes_plain.md
creative_archive_mobile.html
```

Open the fictional sample output:

```bash
open examples/sample_output/creative_archive_mobile.html
```

Regenerate the sample in a temporary folder:

```bash
cp -R examples/sample_export /tmp/apple-notes-idea-archive-sample
python3 scripts/build_archive.py /tmp/apple-notes-idea-archive-sample --title "创意档案馆 / Idea Archive"
open /tmp/apple-notes-idea-archive-sample/creative_archive_mobile.html
```

## Install as a Codex Skill

Copy the skill folder into your Codex skills directory:

```bash
mkdir -p ~/.codex/skills
cp -R skills/apple-notes-idea-archive ~/.codex/skills/
```

Then invoke it in Codex:

```text
Use $apple-notes-idea-archive to export my Apple Notes, classify ideas, add date tags, and create a mobile HTML archive.
```

## Use as Standalone Scripts

Export a single year:

```bash
python3 scripts/export_apple_notes.py --mode year --year 2026 --output notes_export_2026
python3 scripts/build_archive.py notes_export_2026 --title "创意档案馆 / Idea Archive"
```

Export notes created before a year:

```bash
python3 scripts/export_apple_notes.py --mode before-year --year 2026 --output notes_export_before_2026
python3 scripts/build_archive.py notes_export_before_2026 --title "创意档案馆 / Idea Archive"
```

Export all notes:

```bash
python3 scripts/export_apple_notes.py --mode all --output notes_export_all
python3 scripts/build_archive.py notes_export_all --title "创意档案馆 / Idea Archive"
```

macOS may ask for permission to let your terminal or Codex control Notes. Approve it only if you want to export your notes.

## Weekly Refresh

For an ongoing archive, run a full local refresh and generate a change report:

```bash
python3 scripts/update_archive.py
```

This writes real Apple Notes data into `private_export/live/`, which is ignored by Git. The refresh rebuilds the Markdown and HTML archive and creates `weekly_update_report.md` with new notes, changed notes, category changes, asset-value changes, and new high-value candidates.

Each HTML build keeps `creative_archive_mobile.html` as a stable local entry and also writes a dated copy such as `creative_archive_mobile_20260627.html`.

See [docs/AUTOMATION.md](docs/AUTOMATION.md).

## Privacy First

Apple Notes often contains passwords, addresses, medical details, phone numbers, personal links, and private memories. This project is designed for local processing, but you are still responsible for what you publish.

Before sharing a generated archive:

- Do not commit real `notes_export*` folders.
- Review `metadata_with_tags.tsv`, `notes_plain.md`, and `creative_archive_mobile.html`.
- Remove private links, serial numbers, phone numbers, health records, account details, and family information.
- Use fictional sample data for screenshots and demos.

See [docs/PRIVACY.md](docs/PRIVACY.md).

## Publishing to GitHub

This repository is designed to be safe to publish with fictional sample data only. Before your first public release, follow [docs/GITHUB_PUBLISH.md](docs/GITHUB_PUBLISH.md).

## Repository Layout

```text
apple-notes-idea-archive/
  README.md
  LICENSE
  docs/
    INSTALL.md
    PRIVACY.md
    AUTOMATION.md
  scripts/
    export_apple_notes.py
    build_archive.py
    update_archive.py
  skills/
    apple-notes-idea-archive/
      SKILL.md
      agents/openai.yaml
      scripts/
      references/
  examples/
    sample_export/
    sample_output/
  assets/
    screenshots/
```

## Roadmap

- Better category customization.
- Folder-level filtering.
- Safer automatic redaction.
- JSON export for downstream apps.
- Timeline charts.
- Optional static site output.
- More polished sample themes.

## License

MIT
