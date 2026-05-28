#!/usr/bin/env python3
"""Export Apple Notes to HTML files plus tagged metadata.

This script writes and runs a temporary AppleScript. It is macOS-only and
requires the user to grant Notes automation access.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path


def q(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def build_applescript(output_dir: Path, mode: str, year: int | None) -> str:
    out = q(str(output_dir.expanduser().resolve()))
    if mode == "year":
        if not year:
            raise SystemExit("--year is required when --mode year")
        setup = (
            f"set startDate to my makeDate({year}, 1, 1)\n"
            f"set endDate to my makeDate({year + 1}, 1, 1)"
        )
        include_line = "set includeNote to ((cDate ≥ startDate and cDate < endDate) or (mDate ≥ startDate and mDate < endDate))"
    elif mode == "before-year":
        if not year:
            raise SystemExit("--year is required when --mode before-year")
        setup = f"set cutoffDate to my makeDate({year}, 1, 1)"
        include_line = "set includeNote to (cDate < cutoffDate)"
    elif mode == "all":
        setup = ""
        include_line = "set includeNote to true"
    else:
        raise SystemExit(f"Unsupported mode: {mode}")

    return f'''
set exportRoot to "{out}/"
do shell script "mkdir -p " & quoted form of exportRoot

set metadataPath to exportRoot & "metadata.tsv"
set headerLine to "index" & tab & "id" & tab & "name" & tab & "folder" & tab & "creation_date" & tab & "modification_date" & tab & "creative_year" & tab & "creative_month" & tab & "creative_quarter" & tab & "creative_date_tag" & tab & "file" & linefeed
do shell script "printf %s " & quoted form of headerLine & " > " & quoted form of metadataPath

{setup}
set noteIndex to 0

tell application "Notes"
    repeat with n in notes
        set cDate to creation date of n
        set mDate to modification date of n
        {include_line}
        if includeNote then
            set noteIndex to noteIndex + 1
            set noteId to id of n as text
            set noteName to name of n as text
            try
                set folderName to name of container of n as text
            on error
                set folderName to ""
            end try

            set cYear to year of cDate as integer
            set cMonth to my monthNumber(cDate)
            set cQuarter to my quarterNumber(cMonth)
            set cMonthText to my twoDigits(cMonth)
            set dateTag to (cYear as text) & "-" & cMonthText

            set safeFile to "note_" & noteIndex & ".html"
            set outPath to exportRoot & safeFile
            set bodyText to body of n as text
            set f to open for access POSIX file outPath with write permission
            set eof of f to 0
            write bodyText to f as «class utf8»
            close access f

            set metaLine to (noteIndex as text) & tab & noteId & tab & my cleanField(noteName) & tab & my cleanField(folderName) & tab & (cDate as text) & tab & (mDate as text) & tab & (cYear as text) & tab & cMonthText & tab & ("Q" & (cQuarter as text)) & tab & dateTag & tab & safeFile & linefeed
            do shell script "printf %s " & quoted form of metaLine & " >> " & quoted form of metadataPath
        end if
    end repeat
end tell

return noteIndex

on makeDate(y, m, d)
    set outDate to current date
    set year of outDate to y
    set month of outDate to January
    set day of outDate to 1
    set time of outDate to 0
    set month of outDate to m
    set day of outDate to d
    return outDate
end makeDate

on monthNumber(d)
    set m to month of d
    if m is January then return 1
    if m is February then return 2
    if m is March then return 3
    if m is April then return 4
    if m is May then return 5
    if m is June then return 6
    if m is July then return 7
    if m is August then return 8
    if m is September then return 9
    if m is October then return 10
    if m is November then return 11
    return 12
end monthNumber

on quarterNumber(m)
    if m ≤ 3 then return 1
    if m ≤ 6 then return 2
    if m ≤ 9 then return 3
    return 4
end quarterNumber

on twoDigits(n)
    if n < 10 then return "0" & (n as text)
    return n as text
end twoDigits

on cleanField(t)
    set oldDelims to AppleScript's text item delimiters
    set AppleScript's text item delimiters to {{tab, return, linefeed}}
    set parts to text items of (t as text)
    set AppleScript's text item delimiters to " "
    set cleaned to parts as text
    set AppleScript's text item delimiters to oldDelims
    return cleaned
end cleanField
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--mode", choices=["year", "before-year", "all"], default="year")
    parser.add_argument("--year", type=int, help="Year for year/before-year modes")
    parser.add_argument("--keep-script", action="store_true")
    args = parser.parse_args()

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    script = output_dir / "_export_notes.applescript"
    script.write_text(build_applescript(output_dir, args.mode, args.year), encoding="utf-8")

    result = subprocess.run(["osascript", str(script)], text=True, capture_output=True)
    if result.returncode:
        raise SystemExit(result.stderr.strip() or result.stdout.strip())
    if not args.keep_script:
        script.unlink(missing_ok=True)
    print(result.stdout.strip())


if __name__ == "__main__":
    main()
