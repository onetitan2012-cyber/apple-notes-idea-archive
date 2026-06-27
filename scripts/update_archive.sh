#!/bin/zsh
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
EXPORT_DIR="$ROOT_DIR/private_export/live"
TITLE="创意档案馆 / Idea Archive"
MODE="all"
YEAR=""
PYTHON_BIN="${PYTHON_BIN:-python3}"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --export-dir)
      EXPORT_DIR="$2"
      shift 2
      ;;
    --title)
      TITLE="$2"
      shift 2
      ;;
    --mode)
      MODE="$2"
      shift 2
      ;;
    --year)
      YEAR="$2"
      shift 2
      ;;
    *)
      echo "Unsupported argument: $1" >&2
      exit 2
      ;;
  esac
done

mkdir -p "$EXPORT_DIR"
METADATA_PATH="$EXPORT_DIR/metadata.tsv"
printf 'index\tid\tname\tfolder\tcreation_date\tmodification_date\tcreative_year\tcreative_month\tcreative_quarter\tcreative_date_tag\tfile\n' > "$METADATA_PATH"

note_count="$(osascript -e 'tell application "Notes" to get count of notes')"
export_index=0

for ((note_index = 1; note_index <= note_count; note_index++)); do
  if (( note_index == 1 || note_index % 25 == 0 || note_index == note_count )); then
    printf 'Reading Apple Notes: %s/%s\n' "$note_index" "$note_count"
  fi
  note_id="$(osascript -e "tell application \"Notes\" to get id of note $note_index")"
  note_name="$(osascript -e "tell application \"Notes\" to get name of note $note_index")"
  note_body="$(osascript -e "tell application \"Notes\" to get body of note $note_index")"
  created_at="$(osascript -e "tell application \"Notes\" to get creation date of note $note_index")"
  modified_at="$(osascript -e "tell application \"Notes\" to get modification date of note $note_index")"

  export NOTE_MODE="$MODE"
  export NOTE_YEAR="$YEAR"
  export NOTE_CREATED="$created_at"
  export NOTE_MODIFIED="$modified_at"
  include_and_tags="$("$PYTHON_BIN" - <<'PY'
import os, re
from datetime import datetime

mode = os.environ["NOTE_MODE"]
year_text = os.environ.get("NOTE_YEAR", "").strip()
created = os.environ["NOTE_CREATED"]
modified = os.environ["NOTE_MODIFIED"]

def parse(value: str) -> datetime:
    m = re.search(r"(\d{4})年(\d{1,2})月(\d{1,2})日.*?(\d{1,2}):(\d{2}):(\d{2})", value)
    if not m:
        raise SystemExit(f"bad Apple date: {value}")
    y, mo, d, h, mi, s = map(int, m.groups())
    return datetime(y, mo, d, h, mi, s)

created_dt = parse(created)
modified_dt = parse(modified)
year = int(year_text) if year_text else None

include = False
if mode == "all":
    include = True
elif mode == "year":
    if year is None:
        raise SystemExit("--year is required when --mode year")
    start = datetime(year, 1, 1)
    end = datetime(year + 1, 1, 1)
    include = (start <= created_dt < end) or (start <= modified_dt < end)
elif mode == "before-year":
    if year is None:
        raise SystemExit("--year is required when --mode before-year")
    include = created_dt < datetime(year, 1, 1)
else:
    raise SystemExit(f"Unsupported mode: {mode}")

if not include:
    print("0")
else:
    month = f"{created_dt.month:02d}"
    quarter = f"Q{((created_dt.month - 1) // 3) + 1}"
    print("\t".join(["1", str(created_dt.year), month, quarter, f"{created_dt.year}-{month}"]))
PY
)"

  include_flag="${include_and_tags%%$'\t'*}"
  if [[ "$include_flag" != "1" ]]; then
    continue
  fi

  IFS=$'\t' read -r _ creative_year creative_month creative_quarter creative_date_tag <<< "$include_and_tags"
  export_index=$((export_index + 1))
  safe_file="note_${export_index}.html"
  printf '%s' "$note_body" > "$EXPORT_DIR/$safe_file"

  export NOTE_ID="$note_id"
  export NOTE_NAME="$note_name"
  clean_fields="$("$PYTHON_BIN" - <<'PY'
import os
def clean(value: str) -> str:
    return " ".join(value.replace("\t", " ").replace("\r", " ").replace("\n", " ").split())
print(clean(os.environ["NOTE_ID"]))
print(clean(os.environ["NOTE_NAME"]))
PY
)"
  clean_id="$(printf '%s\n' "$clean_fields" | sed -n '1p')"
  clean_name="$(printf '%s\n' "$clean_fields" | sed -n '2p')"

  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n' \
    "$export_index" \
    "$clean_id" \
    "$clean_name" \
    "" \
    "$created_at" \
    "$modified_at" \
    "$creative_year" \
    "$creative_month" \
    "$creative_quarter" \
    "$creative_date_tag" \
    "$safe_file" >> "$METADATA_PATH"
done

PYTHONPYCACHEPREFIX=/private/tmp/codex-pycache "$PYTHON_BIN" "$ROOT_DIR/scripts/update_archive.py" --skip-export --export-dir "$EXPORT_DIR" --title "$TITLE"
