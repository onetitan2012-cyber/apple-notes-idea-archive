# Privacy

Apple Notes can contain very sensitive personal data. Treat every raw export as private by default.

## Local-First Design

The included scripts:

- run locally on macOS;
- read Apple Notes through AppleScript;
- write files to the output directory you choose;
- do not upload notes to a server.

If you use this through an AI coding agent, remember that the agent can read files you ask it to process. Keep the task scoped and inspect outputs before sharing.

## Do Not Commit Real Notes

Do not publish these files if they contain real personal data:

- `metadata.tsv`
- `metadata_with_tags.tsv`
- `notes_plain.md`
- `note_*.html`
- `creative_archive_mobile.html`
- any `notes_export*` directory generated from real Notes

The repository `.gitignore` excludes common real export folder names, but you should still check `git status` before committing.

## Sensitive Data to Remove

Review and remove:

- passwords and tokens;
- phone numbers and addresses;
- medical records;
- financial records;
- private family details;
- account names, serial numbers, and support case numbers;
- private cloud links and download links.

## Safer Demo Practice

For public screenshots and demos:

- use `examples/sample_export`;
- generate sample output from fictional notes;
- avoid showing raw note bodies unless they are fictional;
- prefer summary cards over full raw exports.

