#!/usr/bin/env python3
"""Build Markdown summaries and a mobile HTML reader from Apple Notes exports."""

from __future__ import annotations

import argparse
import csv
import html
import re
from collections import Counter, defaultdict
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


def write_outputs(root: Path, rows: list[dict], title: str) -> None:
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
    write_mobile_html(root, title, rows, candidates)


def md_to_html(md: str) -> str:
    out = []
    for line in md.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("# "):
            out.append(f"<h2>{html.escape(s[2:])}</h2>")
        elif s.startswith("## "):
            out.append(f"<h3>{html.escape(s[3:])}</h3>")
        elif s.startswith("- "):
            out.append(f"<p>• {html.escape(s[2:])}</p>")
        else:
            out.append(f"<p>{html.escape(s)}</p>")
    return "\n".join(out)


def write_mobile_html(root: Path, title: str, rows: list[dict], candidates: list[dict]) -> None:
    cards = []
    for r in candidates[:120]:
        search = html.escape((r.get("creative_date_tag", "") + " " + r["name"] + " " + r["category"] + " " + r["snippet"]).lower())
        cards.append(
            f'<article class="card" data-search="{search}"><div><span>{html.escape(r.get("creative_date_tag",""))}</span>'
            f'<b>{html.escape(r["category"])}</b></div><h3>{html.escape(r["name"])}</h3><p>{html.escape(r["snippet"])}</p></article>'
        )
    docs = []
    for filename in ["summary.md", "creative_timeline.md", "high_value_candidates.md"]:
        docs.append(f'<details><summary>{filename}</summary>{md_to_html((root / filename).read_text(encoding="utf-8"))}</details>')

    html_doc = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}｜Idea Archive</title><style>
body{{margin:0;background:#f6f3ed;color:#24211d;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC",sans-serif;line-height:1.65}}
header,main{{max-width:980px;margin:auto;padding:18px}}h1{{font-size:42px;line-height:1.05}}.stats{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}.stat,.panel,details,.card{{background:#fffdf8;border:1px solid #e4dccf;border-radius:14px;padding:14px;box-shadow:0 12px 28px #2c231814}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}input{{width:100%;padding:12px;border:1px solid #e4dccf;border-radius:10px;font-size:16px}}span{{background:#0f766e;color:white;border-radius:999px;padding:3px 8px;font-size:12px}}b{{float:right;color:#9a3412}}summary{{font-weight:800;cursor:pointer}}@media(max-width:640px){{.stats{{grid-template-columns:1fr}}h1{{font-size:34px}}}}
</style></head><body><header><p>APPLE NOTES IDEA ARCHIVE</p><h1>{html.escape(title)}</h1>
<div class="stats"><div class="stat"><strong>{len(rows)}</strong><br>总条目</div><div class="stat"><strong>{len(candidates)}</strong><br>高价值候选</div><div class="stat"><strong>{len(set(r.get('creative_date_tag','') for r in rows))}</strong><br>月份标签</div></div></header>
<main><section class="panel"><input id="search" placeholder="搜索标题、分类、日期标签"></section><section class="cards" id="cards">{''.join(cards)}</section><section>{''.join(docs)}</section></main>
<script>const input=document.getElementById('search');const cards=[...document.querySelectorAll('.card')];input.addEventListener('input',()=>{{const q=input.value.trim().toLowerCase();cards.forEach(c=>c.style.display=c.dataset.search.includes(q)?'':'none')}});</script>
</body></html>"""
    (root / "creative_archive_mobile.html").write_text(html_doc, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("export_dir")
    parser.add_argument("--title", default="创意档案馆 / Idea Archive")
    args = parser.parse_args()
    root = Path(args.export_dir)
    rows = read_rows(root)
    write_outputs(root, rows, args.title)
    print(f"built {len(rows)} notes in {root}")


if __name__ == "__main__":
    main()
