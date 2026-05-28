# GitHub Publish Checklist

Use this checklist for the first public release.

## 1. Review Privacy

Before committing:

```bash
git status --short
```

Make sure you are not committing real Apple Notes exports such as:

- `notes_export_2026/`
- `notes_export_before_2026/`
- `metadata.tsv` from real notes
- `note_*.html` from real notes
- private screenshots

Only fictional sample data should be committed.

## 2. Configure Git Identity

Set local identity for this repository:

```bash
git config user.name "YOUR_NAME"
git config user.email "YOUR_EMAIL"
```

If you prefer GitHub privacy, use your GitHub noreply email.

## 3. Initial Commit

```bash
git add .
git commit -m "Initial release of Apple Notes Idea Archive"
```

## 4. Create GitHub Repository

Recommended repository name:

```text
apple-notes-idea-archive
```

Recommended description:

```text
Turn Apple Notes into a searchable timeline of ideas, projects, and creative assets.
```

Recommended visibility:

```text
Public
```

## 5. Push

After creating the empty GitHub repository:

```bash
git remote add origin git@github.com:YOUR_USERNAME/apple-notes-idea-archive.git
git push -u origin main
```

## 6. After Publishing

Add GitHub topics:

```text
apple-notes
codex-skill
personal-knowledge-management
idea-management
local-first
macos
python
```

