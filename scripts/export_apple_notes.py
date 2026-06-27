#!/usr/bin/env python3
"""Export Apple Notes to HTML files plus tagged metadata.

This exporter favors reliability over clever AppleScript blocks. It queries
Apple Notes through small one-line ``osascript`` calls, then writes note HTML
and metadata from Python.
"""

from __future__ import annotations

import argparse
import csv
import re
import subprocess
from datetime import datetime
from pathlib import Path


def run_osascript(script: str) -> str:
    result = subprocess.run(["osascript", "-e", script], text=True, capture_output=True)
    if result.returncode:
        raise SystemExit(result.stderr.strip() or result.stdout.strip())
    return result.stdout.rstrip("\n")


def count_notes() -> int:
    return int(run_osascript('tell application "Notes" to get count of notes'))


def fetch_note(index: int) -> dict[str, str]:
    return {
        "id": run_osascript(f'tell application "Notes" to get id of note {index}'),
        "name": run_osascript(f'tell application "Notes" to get name of note {index}'),
        "body": run_osascript(f'tell application "Notes" to get body of note {index}'),
        "creation_date": run_osascript(f'tell application "Notes" to get creation date of note {index}'),
        "modification_date": run_osascript(f'tell application "Notes" to get modification date of note {index}'),
        "folder": "",
    }


def parse_apple_date(value: str) -> datetime:
    match = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日.*?(\d{1,2}):(\d{2}):(\d{2})", value)
    if not match:
        raise SystemExit(f"Unrecognized Apple date format: {value}")
    year, month, day, hour, minute, second = map(int, match.groups())
    return datetime(year, month, day, hour, minute, second)


def include_note(mode: str, year: int | None, created_at: datetime, modified_at: datetime) -> bool:
    if mode == "all":
        return True
    if year is None:
        raise SystemExit("--year is required when mode is not all")
    if mode == "year":
        start = datetime(year, 1, 1)
        end = datetime(year + 1, 1, 1)
        return (start <= created_at < end) or (start <= modified_at < end)
    if mode == "before-year":
        cutoff = datetime(year, 1, 1)
        return created_at < cutoff
    raise SystemExit(f"Unsupported mode: {mode}")


def clean_field(value: str) -> str:
    return " ".join((value or "").replace("\t", " ").replace("\r", " ").replace("\n", " ").split())


def export_notes(output_dir: Path, mode: str, year: int | None) -> int:
    total = count_notes()
    rows: list[dict[str, str]] = []
    for index in range(1, total + 1):
        note = fetch_note(index)
        created_at = parse_apple_date(note["creation_date"])
        modified_at = parse_apple_date(note["modification_date"])
        if not include_note(mode, year, created_at, modified_at):
            continue
        note["creative_year"] = str(created_at.year)
        note["creative_month"] = f"{created_at.month:02d}"
        note["creative_quarter"] = f"Q{((created_at.month - 1) // 3) + 1}"
        note["creative_date_tag"] = f"{created_at.year}-{created_at.month:02d}"
        rows.append(note)

    metadata_path = output_dir / "metadata.tsv"
    with metadata_path.open("w", encoding="utf-8", newline="") as metadata_file:
        writer = csv.writer(metadata_file, delimiter="\t")
        writer.writerow(
            [
                "index",
                "id",
                "name",
                "folder",
                "creation_date",
                "modification_date",
                "creative_year",
                "creative_month",
                "creative_quarter",
                "creative_date_tag",
                "file",
            ]
        )
        for export_index, row in enumerate(rows, start=1):
            safe_file = f"note_{export_index}.html"
            (output_dir / safe_file).write_text(row["body"], encoding="utf-8")
            writer.writerow(
                [
                    export_index,
                    clean_field(row["id"]),
                    clean_field(row["name"]),
                    clean_field(row["folder"]),
                    row["creation_date"],
                    row["modification_date"],
                    row["creative_year"],
                    row["creative_month"],
                    row["creative_quarter"],
                    row["creative_date_tag"],
                    safe_file,
                ]
            )
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--mode", choices=["year", "before-year", "all"], default="year")
    parser.add_argument("--year", type=int, help="Year for year/before-year modes")
    args = parser.parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    count = export_notes(output_dir, args.mode, args.year)
    print(count)


if __name__ == "__main__":
    main()
