#!/usr/bin/env python3
"""Refresh a local Apple Notes idea archive and write an update report."""

from __future__ import annotations

import argparse
import csv
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXPORT_DIR = ROOT / "private_export" / "live"
STATE_DIRNAME = ".archive_state"


def archive_date_from_title(title: str) -> str:
    match = re.search(r"(20\d{2})[-_/年.]?(\d{2})[-_/月.]?(\d{2})", title)
    if match:
        return "".join(match.groups())
    return datetime.now().strftime("%Y%m%d")


def run(cmd: list[str], cwd: Path) -> None:
    print("+ " + " ".join(cmd))
    result = subprocess.run(cmd, cwd=cwd, text=True)
    if result.returncode:
        raise SystemExit(result.returncode)


def read_tsv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def row_key(row: dict[str, str]) -> str:
    note_id = row.get("id", "").strip()
    if note_id:
        return "id:" + note_id
    return "fallback:" + "\t".join(
        [
            row.get("name", ""),
            row.get("folder", ""),
            row.get("creation_date", ""),
        ]
    )


def short(text: str, limit: int = 90) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= limit else text[: limit - 1] + "..."


def snapshot_previous(export_dir: Path) -> Path | None:
    previous = export_dir / "metadata_with_tags.tsv"
    if not previous.exists():
        return None
    state_dir = export_dir / STATE_DIRNAME
    state_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = state_dir / f"metadata_with_tags-{stamp}.tsv"
    shutil.copy2(previous, target)
    shutil.copy2(previous, state_dir / "metadata_with_tags.previous.tsv")
    return target


def changed_fields(old: dict[str, str], new: dict[str, str]) -> list[str]:
    fields = [
        "name",
        "folder",
        "modification_date",
        "creative_date_tag",
        "category",
        "maturity",
        "asset_value",
        "snippet",
    ]
    return [field for field in fields if field in old and (old.get(field, "") != new.get(field, ""))]


def render_report(
    export_dir: Path,
    previous_rows: list[dict[str, str]],
    current_rows: list[dict[str, str]],
    title: str,
    snapshot_path: Path | None,
) -> str:
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    old = {row_key(row): row for row in previous_rows}
    new = {row_key(row): row for row in current_rows}

    added = [new[k] for k in sorted(new.keys() - old.keys(), key=lambda key: new[key].get("creative_date_tag", ""))]
    removed = [old[k] for k in sorted(old.keys() - new.keys(), key=lambda key: old[key].get("creative_date_tag", ""))]

    changed: list[tuple[dict[str, str], list[str]]] = []
    category_changed: list[tuple[dict[str, str], str, str]] = []
    value_changed: list[tuple[dict[str, str], str, str]] = []
    for key in sorted(new.keys() & old.keys(), key=lambda item: new[item].get("creative_date_tag", "")):
        fields = changed_fields(old[key], new[key])
        if fields:
            changed.append((new[key], fields))
        if "category" in old[key] and old[key].get("category", "") != new[key].get("category", ""):
            category_changed.append((new[key], old[key].get("category", ""), new[key].get("category", "")))
        if "asset_value" in old[key] and old[key].get("asset_value", "") != new[key].get("asset_value", ""):
            value_changed.append((new[key], old[key].get("asset_value", ""), new[key].get("asset_value", "")))

    high_value = [
        row
        for row in added
        if row.get("asset_value") in {"高", "中", "业务资产"}
        and row.get("category") not in {"生活行政/资料", "健康/医疗/身体"}
    ]

    lines = [
        f"# {title} 更新报告",
        "",
        f"- 生成时间: {now}",
        f"- 输出目录: `{export_dir}`",
        f"- 本次总条目: {len(current_rows)}",
        f"- 上次总条目: {len(previous_rows)}",
        f"- 新增: {len(added)}",
        f"- 修改: {len(changed)}",
        f"- 删除或不再匹配: {len(removed)}",
        f"- 新增高价值候选: {len(high_value)}",
    ]
    if snapshot_path:
        lines.append(f"- 上次快照: `{snapshot_path}`")
    else:
        lines.append("- 上次快照: 无，这是第一次生成或未发现历史元数据。")

    def section(name: str, rows: list[str]) -> None:
        lines.extend(["", f"## {name}", ""])
        lines.extend(rows if rows else ["- 无"])

    section(
        "新增条目",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')} "
            f"({row.get('category','')}, {row.get('asset_value','')})：{short(row.get('snippet',''))}"
            for row in added[:80]
        ],
    )
    section(
        "修改条目",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')}：{', '.join(fields)}"
            for row, fields in changed[:80]
        ],
    )
    section(
        "新增高价值候选",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')} "
            f"({row.get('category','')}, {row.get('asset_value','')})：{short(row.get('snippet',''), 130)}"
            for row in high_value[:40]
        ],
    )
    section(
        "分类变化",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')}：{before} -> {after}"
            for row, before, after in category_changed[:60]
        ],
    )
    section(
        "资产价值变化",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')}：{before} -> {after}"
            for row, before, after in value_changed[:60]
        ],
    )
    section(
        "删除或不再匹配",
        [
            f"- `{row.get('creative_date_tag','')}` {row.get('name','')}"
            for row in removed[:60]
        ],
    )
    lines.extend(
        [
            "",
            "## 本次生成文件",
            "",
            "- `summary.md`",
            "- `creative_timeline.md`",
            "- `project_priority.md`",
            "- `prompt_template_index.md`",
            "- `publishable_series.md`",
            "- `idea_inventory.md`",
            "- `high_value_candidates.md`",
            "- `metadata_with_tags.tsv`",
            "- `notes_plain.md`",
            "- `creative_archive_mobile.html`",
            f"- `creative_archive_mobile_{archive_date_from_title(title)}.html`",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--export-dir", default=str(DEFAULT_EXPORT_DIR), help="Local private export/output directory")
    parser.add_argument("--title", default="创意档案馆 / Idea Archive")
    parser.add_argument("--mode", choices=["all", "year", "before-year"], default="all")
    parser.add_argument("--year", type=int)
    parser.add_argument("--skip-export", action="store_true", help="Reuse the current export directory; useful for tests")
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    export_dir = Path(args.export_dir).expanduser().resolve()
    export_dir.mkdir(parents=True, exist_ok=True)
    output_date = archive_date_from_title(args.title)

    snapshot = snapshot_previous(export_dir)
    previous_rows = read_tsv(export_dir / STATE_DIRNAME / "metadata_with_tags.previous.tsv")

    if not args.skip_export:
        export_cmd = [
            args.python,
            str(ROOT / "scripts" / "export_apple_notes.py"),
            "--mode",
            args.mode,
            "--output",
            str(export_dir),
        ]
        if args.mode in {"year", "before-year"}:
            if not args.year:
                raise SystemExit("--year is required for --mode year and --mode before-year")
            export_cmd.extend(["--year", str(args.year)])
        run(export_cmd, ROOT)

    run(
        [
            args.python,
            str(ROOT / "scripts" / "build_archive.py"),
            str(export_dir),
            "--title",
            args.title,
            "--date",
            output_date,
        ],
        ROOT,
    )

    current_rows = read_tsv(export_dir / "metadata_with_tags.tsv")
    report = render_report(export_dir, previous_rows, current_rows, args.title, snapshot)
    report_path = export_dir / "weekly_update_report.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"wrote {report_path}")


if __name__ == "__main__":
    main()
