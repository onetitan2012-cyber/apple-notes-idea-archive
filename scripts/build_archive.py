#!/usr/bin/env python3
"""Build Markdown summaries and a mobile HTML reader from Apple Notes exports."""

from __future__ import annotations

import argparse
import csv
import html
import re
from collections import Counter, defaultdict
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path


RULES = [
    ("AI视觉/提示词", "提示词 prompt 海报 视觉 生成 AI AIGC 拟人 设计 写真 图 照片 漫画 MV Sora gif 九宫格 角色设定 拆解 渲染 3D".split()),
    ("AI产品/App想法", "app 小程序 系统 工具 推荐 共享 社交 游戏 文字冒险 穿越 数据化 人生 时间线 健康 习惯 食谱 助手 大数据 VR化 NFT".split()),
    ("游戏/IP/内容选题", "游戏 魔兽 wow 三体 西游 三国 金庸 海贼 历史 皇帝 名人 漫画 奥特曼 C罗 梅西 城市 省 民族 故事 小说 真人版 名场面".split()),
    ("业务/产品/客户调研", "驾校 模拟器 科二 科三 学车 教练 车辆 方向盘 档杆 踏板 倒库 侧方 曲线 坡起 客户 设备 硬件 软件 课程 培训 调研 实施 发货 工厂 产品线".split()),
    ("家庭/教育/成长", "孩子 家长会 成长 体育 小学 初中 零花钱 家庭 父母 训练目标 成长信".split()),
    ("健康/医疗/身体", "牙 种牙 口腔 中医 理疗 视力 静脉曲张 疫苗 体温 药 医院 胃 健康".split()),
    ("生活行政/资料", "发票 公积金 税 地址 电话 密码 序列号 网盘 链接 记帐 开销 物业 酒店 出差 面试 保养 电池 尺寸 买 付款 扣费 投诉".split()),
    ("旅行/地点/文化", "旅游 景区 古迹 旅行 长城 沙漠 西安 敦煌 城市 地图 省 民族 酒店".split()),
    ("个人观点/文章", "如何看待 总结 法则 观点 公信力 梦想 决策 复盘 年度报告 创业 信息化".split()),
]


class TextExtractor(HTMLParser):
    block_tags = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag in self.block_tags:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.block_tags:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def text(self) -> str:
        s = html.unescape("".join(self.parts))
        s = re.sub(r"\r", "\n", s)
        s = re.sub(r"[ \t\f\v]+", " ", s)
        s = re.sub(r" *\n *", "\n", s)
        s = re.sub(r"\n{3,}", "\n\n", s)
        return s.strip()


def classify(text: str) -> str:
    scores = []
    low = text.lower()
    for cat, keywords in RULES:
        score = sum(1 for k in keywords if k.lower() in low)
        if score:
            scores.append((score, cat))
    return sorted(scores, reverse=True)[0][1] if scores else "碎片/待归档"


def maturity(row: dict, category: str) -> str:
    text = row["name"] + " " + row.get("snippet", "")
    length = int(row.get("text_len") or 0)
    if category in {"生活行政/资料", "健康/医疗/身体"}:
        return "可归档"
    if length > 800 or any(k in text for k in ["Prompt", "prompt", "提示词", "方案", "报告", "总结", "规则", "清单"]):
        return "可整理"
    if any(k in text for k in ["做一个", "设计", "生成", "app", "游戏", "系列", "项目"]):
        return "可扩写"
    return "碎片"


def asset_value(category: str, text: str) -> str:
    if category in {"AI视觉/提示词", "AI产品/App想法"}:
        return "高"
    if category in {"游戏/IP/内容选题", "个人观点/文章", "旅行/地点/文化"}:
        return "中"
    if category == "业务/产品/客户调研":
        return "业务资产"
    return "低"


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        out.append("| " + " | ".join(str(c).replace("|", "/").replace("\n", " ") for c in row) + " |")
    return "\n".join(out)


def read_rows(root: Path) -> list[dict]:
    metadata = root / "metadata.tsv"
    rows = list(csv.DictReader(metadata.open(encoding="utf-8"), delimiter="\t"))
    for row in rows:
        p = TextExtractor()
        p.feed((root / row["file"]).read_text(encoding="utf-8", errors="replace"))
        text = p.text()
        row["plain_text"] = text
        row["text_len"] = str(len(text))
        row["snippet"] = re.sub(r"\s+", " ", text)[:180]
        category = classify(row["name"] + " " + row["snippet"])
        row["category"] = category
        row["maturity"] = maturity(row, category)
        row["asset_value"] = asset_value(category, row["name"] + " " + row["snippet"])
    return rows


def write_outputs(root: Path, rows: list[dict], title: str, output_date: str | None = None) -> None:
    plain = []
    for r in rows:
        plain.append(
            f"## {r['index']}. [{r.get('creative_date_tag','')}] {r['name']}\n\n"
            f"- 创意日期标签: {r.get('creative_date_tag','')} / {r.get('creative_year','')}-{r.get('creative_quarter','')}\n"
            f"- 创建: {r['creation_date']}\n- 修改: {r['modification_date']}\n- 文件: {r['file']}\n\n{r['plain_text']}\n"
        )
    (root / "notes_plain.md").write_text("\n---\n\n".join(plain), encoding="utf-8")

    fields = [k for k in rows[0].keys() if k != "plain_text"]
    with (root / "metadata_with_tags.tsv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter="\t")
        w.writeheader()
        w.writerows([{k: v for k, v in r.items() if k != "plain_text"} for r in rows])

    cat = Counter(r["category"] for r in rows)
    year = Counter(r.get("creative_year", "") for r in rows)
    month = Counter(r.get("creative_date_tag", "") for r in rows)

    summary = [
        f"# {title} 总结",
        "",
        f"共整理 {len(rows)} 条 Apple Notes。时间标签使用创建日期生成。",
        "",
        "## 分类统计",
        "",
        md_table(["类别", "数量"], [[k, v] for k, v in cat.most_common()]),
        "",
        "## 年度分布",
        "",
        md_table(["年份", "数量"], [[k, v] for k, v in sorted(year.items()) if k]),
        "",
        "## 初步判断",
        "",
        "- 将 `高` 和 `中` 资产价值的条目优先做成项目、提示词模板或可发布内容。",
        "- 将 `生活行政/资料`、`健康/医疗/身体` 默认保持私密归档，不在公开摘要中展开。",
        "- 对 `业务资产` 单独沉淀成产品经验、客户调研或落地方法论。",
    ]
    (root / "summary.md").write_text("\n".join(summary), encoding="utf-8")

    timeline_rows = []
    by_month: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_month[r.get("creative_date_tag", "")].append(r)
    for m, n in month.most_common(20):
        reps = "；".join(x["name"][:22] for x in by_month[m][:4])
        timeline_rows.append([m, n, reps])
    (root / "creative_timeline.md").write_text(
        "# 创意时间线\n\n" + md_table(["月份标签", "数量", "代表条目"], timeline_rows) + "\n",
        encoding="utf-8",
    )

    inventory = [["#", "创意日期", "标题", "主类", "成熟度", "资产价值", "摘要"]]
    inv_rows = [
        [r["index"], r.get("creative_date_tag", ""), r["name"][:48], r["category"], r["maturity"], r["asset_value"], r["snippet"][:90]]
        for r in rows
    ]
    (root / "idea_inventory.md").write_text("# 结构化清单\n\n" + md_table(inventory[0], inv_rows), encoding="utf-8")

    candidates = [r for r in rows if r["asset_value"] in {"高", "中"} and r["category"] not in {"生活行政/资料", "健康/医疗/身体"}]
    lines = ["# 高价值创意候选", ""]
    for category in sorted({r["category"] for r in candidates}):
        lines.extend([f"## {category}", ""])
        for r in [x for x in candidates if x["category"] == category][:40]:
            lines.append(f"- `{r.get('creative_date_tag','')}` {r['name']}：{r['snippet'][:140]}")
        lines.append("")
    (root / "high_value_candidates.md").write_text("\n".join(lines), encoding="utf-8")

    priority_order = {"高": 0, "业务资产": 1, "中": 2, "低": 3}
    maturity_order = {"可发布": 0, "可执行": 1, "可整理": 2, "可扩写": 3, "碎片": 4, "可归档": 5}
    priority = sorted(
        [r for r in rows if r["asset_value"] in {"高", "业务资产", "中"}],
        key=lambda r: (
            priority_order.get(r["asset_value"], 9),
            maturity_order.get(r["maturity"], 9),
            r.get("creative_date_tag", ""),
        ),
        reverse=False,
    )
    priority_rows = [
        [r.get("creative_date_tag", ""), r["name"][:48], r["category"], r["maturity"], r["asset_value"], r["snippet"][:100]]
        for r in priority[:120]
    ]
    (root / "project_priority.md").write_text(
        "# 项目优先级\n\n"
        "按资产价值、成熟度与可继续推进程度整理，优先用于决定下一步项目化方向。\n\n"
        + md_table(["创意日期", "标题", "主类", "成熟度", "资产价值", "摘要"], priority_rows),
        encoding="utf-8",
    )

    prompt_rows = [
        [r.get("creative_date_tag", ""), r["name"][:52], r["maturity"], r["snippet"][:130]]
        for r in rows
        if r["category"] == "AI视觉/提示词"
    ]
    (root / "prompt_template_index.md").write_text(
        "# 提示词模板库\n\n"
        "从备忘录中提取的 AI 视觉、生成式创作与提示词方法，适合继续整理成可复用模板。\n\n"
        + md_table(["创意日期", "标题", "成熟度", "摘要"], prompt_rows),
        encoding="utf-8",
    )

    publishable = [
        r
        for r in candidates
        if r["category"] in {"AI视觉/提示词", "AI产品/App想法", "游戏/IP/内容选题", "个人观点/文章", "旅行/地点/文化"}
    ]
    publishable_lines = ["# 可发布系列", "", "按主题聚合可继续扩写、连载或视觉化发布的候选。", ""]
    for category in sorted({r["category"] for r in publishable}):
        publishable_lines.extend([f"## {category}", ""])
        for r in [x for x in publishable if x["category"] == category][:40]:
            publishable_lines.append(f"- `{r.get('creative_date_tag','')}` {r['name']}：{r['snippet'][:140]}")
        publishable_lines.append("")
    (root / "publishable_series.md").write_text("\n".join(publishable_lines), encoding="utf-8")
    write_mobile_html(root, title, rows, candidates, archive_date(root, title, output_date))


def archive_date(root: Path, title: str, explicit_date: str | None = None) -> str:
    if explicit_date:
        date = explicit_date
    else:
        match = re.search(r"(20\d{2})[-_/年.]?(\d{2})[-_/月.]?(\d{2})", title)
        if not match:
            match = re.search(r"run-(20\d{2})-(\d{2})-(\d{2})", root.name)
        if match:
            date = "".join(match.groups())
        else:
            date = datetime.now().strftime("%Y%m%d")
    if not re.fullmatch(r"20\d{6}", date):
        raise SystemExit(f"Invalid archive date for dated HTML filename: {date}")
    return date


def inline_md(text: str) -> str:
    escaped = html.escape(text)
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)


def md_to_html(md: str) -> str:
    out: list[str] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s.startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*:?-+", lines[i + 1].strip()):
            table_lines = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                table_lines.append(lines[i].strip())
                i += 1
            parsed = [[inline_md(cell.strip()) for cell in line.strip("|").split("|")] for line in table_lines]
            headers, body = parsed[0], parsed[2:]
            out.append(
                '<div class="table-wrap"><table><thead><tr>'
                + "".join(f"<th>{cell}</th>" for cell in headers)
                + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in body)
                + "</tbody></table></div>"
            )
            continue
        if s.startswith("# "):
            out.append(f"<h2>{inline_md(s[2:])}</h2>")
        elif s.startswith("## "):
            out.append(f"<h3>{inline_md(s[3:])}</h3>")
        elif s.startswith("### "):
            out.append(f"<h4>{inline_md(s[4:])}</h4>")
        elif s.startswith("- "):
            items = []
            while i < len(lines) and lines[i].strip().startswith("- "):
                items.append(f"<li>{inline_md(lines[i].strip()[2:])}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        elif re.match(r"^\d+\.\s+", s):
            items = []
            while i < len(lines) and re.match(r"^\d+\.\s+", lines[i].strip()):
                item_text = re.sub(r"^\d+\.\s+", "", lines[i].strip())
                items.append(f"<li>{inline_md(item_text)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        else:
            out.append(f"<p>{inline_md(s)}</p>")
        i += 1
    return "\n".join(out)


def write_mobile_html(root: Path, title: str, rows: list[dict], candidates: list[dict], output_date: str) -> None:
    cards = []
    for r in candidates[:120]:
        search = html.escape((r.get("creative_date_tag", "") + " " + r["name"] + " " + r["category"] + " " + r["snippet"]).lower())
        cards.append(
            f'<article class="idea-card" data-search="{search}" data-cat="{html.escape(r["category"])}">'
            f'<div class="card-top"><span class="date">{html.escape(r.get("creative_date_tag",""))}</span>'
            f'<span class="cat">{html.escape(r["category"])}</span></div>'
            f'<h3>{html.escape(r["name"])}</h3><p>{html.escape(r["snippet"])}</p></article>'
        )

    report_specs = [
        ("doc-update", "本次更新报告", "weekly_update_report.md"),
        ("doc-summary", "总体总结", "summary.md"),
        ("doc-timeline", "创意时间线", "creative_timeline.md"),
        ("doc-priority", "项目优先级", "project_priority.md"),
        ("doc-prompts", "提示词模板库", "prompt_template_index.md"),
        ("doc-publishable", "可发布系列", "publishable_series.md"),
        ("doc-inventory", "结构化清单", "idea_inventory.md"),
        ("doc-candidates", "高价值候选", "high_value_candidates.md"),
    ]
    docs = []
    file_links = []
    for section_id, label, filename in report_specs:
        path = root / filename
        if path.exists():
            docs.append(
                f'<details class="doc" id="{section_id}"{" open" if section_id == "doc-update" else ""}>'
                f'<summary>{label}<span>{filename}</span></summary>'
                f'<div class="doc-body">{md_to_html(path.read_text(encoding="utf-8"))}</div></details>'
            )
            file_links.append(f'<a href="#{section_id}">{label}</a>')

    before_2026 = sum(1 for r in rows if r.get("creative_year", "") and r.get("creative_year", "") < "2026")
    in_2026 = sum(1 for r in rows if r.get("creative_year", "") == "2026")

    html_doc = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>创意档案馆｜Idea Archive</title>
<style>
:root{{--bg:#f6f3ed;--paper:#fffdf8;--ink:#24211d;--muted:#746d63;--line:#e4dccf;--accent:#0f766e;--accent2:#9a3412;--soft:#e8f3ef;--shadow:0 12px 28px rgba(44,35,24,.08)}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","PingFang SC","Microsoft YaHei",sans-serif;line-height:1.65}} a{{color:var(--accent);text-decoration:none}}
header{{padding:28px 18px 18px;background:linear-gradient(180deg,#fffaf0 0%,#f6f3ed 100%);border-bottom:1px solid var(--line)}} .hero{{max-width:980px;margin:0 auto}} .kicker{{color:var(--accent2);font-weight:700;font-size:13px;letter-spacing:.04em}} h1{{margin:8px 0;font-size:clamp(30px,8vw,54px);line-height:1.05;letter-spacing:0}} .lead{{margin:0;color:var(--muted);font-size:16px}}
.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-top:18px}} .stat{{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:12px;box-shadow:var(--shadow)}} .stat b{{display:block;font-size:24px;line-height:1}} .stat span{{color:var(--muted);font-size:12px}}
.nav-wrap{{position:sticky;top:0;z-index:5;background:rgba(246,243,237,.94);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}} nav{{max-width:980px;margin:0 auto;display:flex;justify-content:center;gap:8px;overflow-x:auto;padding:10px 14px}} nav a{{white-space:nowrap;background:var(--paper);border:1px solid var(--line);color:var(--ink);border-radius:999px;padding:8px 12px;font-size:13px}}
main{{max-width:980px;margin:0 auto;padding:18px}} .panel{{background:var(--paper);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);padding:16px;margin:0 0 16px}} .panel h2{{margin:0 0 10px;font-size:22px}} .insight-grid{{display:grid;gap:10px}} .insight{{border-left:4px solid var(--accent);background:var(--soft);border-radius:8px;padding:12px}} .insight b{{display:block;margin-bottom:4px}}
.searchbar{{display:flex;gap:8px;margin:12px 0}} .searchbar input{{width:100%;border:1px solid var(--line);border-radius:10px;padding:12px;font-size:16px;background:#fff}} .chips{{display:flex;gap:8px;overflow-x:auto;padding-bottom:6px}} .chip{{border:1px solid var(--line);background:#fff;border-radius:999px;padding:7px 10px;font-size:12px;white-space:nowrap;color:var(--muted)}} .cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}} .idea-card{{border:1px solid var(--line);background:#fff;border-radius:12px;padding:13px}} .card-top{{display:flex;justify-content:space-between;gap:8px;align-items:center;margin-bottom:8px}} .date{{color:#fff;background:var(--accent);border-radius:999px;padding:3px 8px;font-size:12px}} .cat{{color:var(--accent2);font-size:12px;font-weight:700}} .idea-card h3{{margin:0 0 6px;font-size:17px;line-height:1.35}} .idea-card p{{margin:0;color:var(--muted);font-size:14px}}
.doc{{background:var(--paper);border:1px solid var(--line);border-radius:14px;box-shadow:var(--shadow);margin-bottom:14px;overflow:hidden}} .doc summary{{cursor:pointer;padding:15px 16px;font-weight:800;list-style:none}} .doc summary::-webkit-details-marker{{display:none}} .doc summary span{{display:block;color:var(--muted);font-weight:400;font-size:12px;margin-top:2px;word-break:break-all}} .doc[open] summary{{border-bottom:1px solid var(--line)}} .doc-body{{padding:4px 16px 18px}} .doc-body h2{{font-size:22px;margin:22px 0 8px}} .doc-body h3{{font-size:18px;margin:18px 0 6px}} .doc-body h4{{font-size:16px;margin:16px 0 4px}} .doc-body p,.doc-body li{{font-size:15px}} .doc-body code{{background:#f1ece2;border-radius:5px;padding:1px 4px}}
.table-wrap{{overflow-x:auto;border:1px solid var(--line);border-radius:10px;margin:12px 0}} table{{border-collapse:collapse;min-width:640px;width:100%;background:#fff}} th,td{{border-bottom:1px solid var(--line);padding:9px 10px;text-align:left;vertical-align:top;font-size:13px}} th{{background:#f3eee5;position:sticky;top:0}} .file-links{{display:grid;gap:8px}} .file-links a{{display:block;background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px 12px;color:var(--ink)}} .file-note{{color:var(--muted);font-size:14px;margin:0 0 12px}} footer{{padding:28px 18px 48px;color:var(--muted);text-align:center}}
@media(max-width:640px){{header{{padding-top:22px}}.stats{{grid-template-columns:1fr}}main{{padding:14px}}.panel{{border-radius:12px}}}}
</style>
</head>
<body>
<header><div class="hero"><div class="kicker">APPLE NOTES IDEA ARCHIVE</div><h1>创意档案馆</h1><p class="lead">Idea Archive</p><p class="lead">把 Apple Notes 里的灵感整理成时间线、项目库和可发布作品。{html.escape(title)}</p>
<div class="stats"><div class="stat"><b>{before_2026}</b><span>2026 年之前</span></div><div class="stat"><b>{in_2026}</b><span>2026 年</span></div><div class="stat"><b>{len(rows)}</b><span>总条目</span></div></div></div></header>
<div class="nav-wrap"><nav><a href="#overview">总览</a><a href="#candidates">高价值候选</a><a href="#docs">完整报告</a><a href="#files">文件入口</a></nav></div>
<main>
<section id="overview" class="panel"><h2>先看这三点</h2><div class="insight-grid"><div class="insight"><b>2013-2024 是积累期</b>大量内容来自真实业务、产品落地、家庭生活和文化兴趣。</div><div class="insight"><b>2025 是爆发期</b>AI 视觉、提示词、IP 二创、AI 游戏和人格拆解密集出现。</div><div class="insight"><b>2026 是收束与系列化阶段</b>开始形成项目优先级、提示词模板库和可发布系列。</div></div></section>
<section id="candidates" class="panel"><h2>高价值候选</h2><p class="lead">默认展示可继续产品化、模板化或发布的候选；生活行政、医疗、联系人等私密归档没有铺在这里。</p><div class="searchbar"><input id="search" type="search" placeholder="搜索：提示词 / 游戏 / 时间线 / 2025-12 / 穿越"></div><div class="chips"><span class="chip">AI视觉/提示词</span><span class="chip">AI产品/App想法</span><span class="chip">游戏/IP/内容选题</span><span class="chip">个人观点/文章</span></div><div class="cards" id="cards">{''.join(cards)}</div></section>
<section id="docs">{''.join(docs)}</section>
<section id="files" class="panel"><h2>文件入口</h2><p class="file-note">跳转到本 HTML 内的对应报告，避免 Safari 直接打开本地 Markdown 时中文乱码。</p><div class="file-links">{''.join(file_links)}</div></section>
</main>
<footer>生成文件：creative_archive_mobile_{output_date}.html</footer>
<script>
const input=document.getElementById('search');const cards=[...document.querySelectorAll('.idea-card')];input.addEventListener('input',()=>{{const q=input.value.trim().toLowerCase();cards.forEach(card=>{{card.style.display=card.dataset.search.includes(q)?'':'none'}})}});function openHashDetails(){{const id=location.hash.slice(1);if(!id)return;const target=document.getElementById(id);if(target&&target.tagName.toLowerCase()==='details')target.open=true}}window.addEventListener('hashchange',openHashDetails);openHashDetails();
</script>
</body></html>"""
    (root / "creative_archive_mobile.html").write_text(html_doc, encoding="utf-8")
    (root / f"creative_archive_mobile_{output_date}.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("export_dir")
    parser.add_argument("--title", default="创意档案馆 / Idea Archive")
    parser.add_argument("--date", help="Generation date for dated HTML filename, formatted as YYYYMMDD")
    args = parser.parse_args()
    root = Path(args.export_dir)
    rows = read_rows(root)
    write_outputs(root, rows, args.title, args.date)
    print(f"built {len(rows)} notes in {root}")


if __name__ == "__main__":
    main()
