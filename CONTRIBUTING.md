# Contributing

Contributions are welcome, especially around:

- safer local redaction;
- better category configuration;
- improved mobile HTML themes;
- additional sample data;
- support for other local note sources.

## Privacy Rule

Do not include real Apple Notes exports in issues, pull requests, screenshots, or examples.

Use fictional data. If a bug requires a reproduction case, create a minimal fake note that shows the same structure without exposing private content.

## Development Check

Run:

```bash
PYTHONPYCACHEPREFIX=/tmp/pycache-idea-archive python3 -m py_compile scripts/export_apple_notes.py scripts/build_archive.py
cp -R examples/sample_export /tmp/apple-notes-idea-archive-sample
python3 scripts/build_archive.py /tmp/apple-notes-idea-archive-sample --title "创意档案馆 / Idea Archive"
```

Review generated files before committing.
