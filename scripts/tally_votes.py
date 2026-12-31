#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""零依赖统计例会最佳投票结果（支持腾讯问卷/WPS/Excel 导出的 .xlsx 与 .csv）。

仅使用 Python 3 标准库（无需安装 pandas / openpyxl），Windows 与 macOS 开箱即用。

用法：
    python3 scripts/tally_votes.py "第252期-最佳投票.xlsx"
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = {"main": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
COL_REF_RE = re.compile(r"^([A-Z]+)\d+$")


def col_to_index(col_letters: str) -> int:
    idx = 0
    for ch in col_letters:
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def read_xlsx_rows(path: Path) -> list[list[str]]:
    with zipfile.ZipFile(path, "r") as zf:
        shared_strings: list[str] = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("main:si", NS):
                parts = [t.text or "" for t in si.findall(".//main:t", NS)]
                shared_strings.append("".join(parts))

        sheet_names = sorted(
            n for n in zf.namelist()
            if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")
        )
        if not sheet_names:
            raise ValueError(f"未在 {path.name} 中找到工作表")

        sheet_root = ET.fromstring(zf.read(sheet_names[0]))
        rows: list[list[str]] = []
        max_cols = 0
        parsed_rows: list[dict[int, str]] = []

        for row_el in sheet_root.findall(".//main:sheetData/main:row", NS):
            row_map: dict[int, str] = {}
            for idx_fallback, cell in enumerate(row_el.findall("main:c", NS)):
                ref = cell.attrib.get("r", "")
                m = COL_REF_RE.match(ref)
                col_idx = col_to_index(m.group(1)) if m else idx_fallback
                cell_type = cell.attrib.get("t", "")

                val = ""
                if cell_type == "s":
                    v_el = cell.find("main:v", NS)
                    if v_el is not None and v_el.text is not None:
                        s_idx = int(v_el.text)
                        if 0 <= s_idx < len(shared_strings):
                            val = shared_strings[s_idx]
                elif cell_type == "inlineStr":
                    parts = [t.text or "" for t in cell.findall(".//main:t", NS)]
                    val = "".join(parts)
                else:
                    v_el = cell.find("main:v", NS)
                    if v_el is not None and v_el.text is not None:
                        val = v_el.text

                row_map[col_idx] = val.strip()
                if col_idx + 1 > max_cols:
                    max_cols = col_idx + 1
            if any(row_map.values()):
                parsed_rows.append(row_map)

        for row_map in parsed_rows:
            rows.append([row_map.get(i, "") for i in range(max_cols)])
        return rows


def read_csv_rows(path: Path) -> list[list[str]]:
    for enc in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            text = path.read_text(encoding=enc)
            reader = csv.reader(text.splitlines())
            return [[c.strip() for c in row] for row in reader if any(c.strip() for c in row)]
        except UnicodeDecodeError:
            continue
    raise ValueError(f"无法识别 {path.name} 的文本编码")


MULTI_SPLIT_RE = re.compile(r"[，,;；]\s*(?=[^，,;；：:《》\n]{1,24}[：:《-])")


def expand_votes(values: list[str]) -> list[str]:
    """拆分多选题里被逗号拼在一起的多个候选项，同时保留题目内部的普通逗号。"""
    expanded: list[str] = []
    for v in values:
        parts = [p.strip() for p in MULTI_SPLIT_RE.split(v) if p.strip()]
        expanded.extend(parts if parts else [v])
    return expanded


def tally(path: Path) -> dict:
    suffix = path.suffix.lower()
    if suffix == ".xlsx":
        rows = read_xlsx_rows(path)
    elif suffix in (".csv", ".tsv"):
        rows = read_csv_rows(path)
    else:
        raise ValueError(f"暂不支持的文件格式：{suffix}（请传入 .xlsx 或 .csv）")

    if len(rows) < 2:
        return {"file": path.name, "total_ballots": 0, "awards": [], "warnings": ["表格为空或只有表头"]}

    headers = rows[0]
    data_rows = rows[1:]
    awards = []
    warnings = []
    extra_feedback = {}

    for col_idx, header in enumerate(headers):
        if not header:
            continue
        values = [r[col_idx].strip() for r in data_rows if col_idx < len(r) and r[col_idx].strip()]
        if "最佳" in header:
            counts = Counter(expand_votes(values))
            ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            top_votes = ranked[0][1] if ranked else 0
            winners = [opt for opt, cnt in ranked if cnt == top_votes] if top_votes > 0 else []
            is_tie = len(winners) > 1
            if is_tie:
                warnings.append(
                    f"「{header}」出现平票（{' / '.join(winners)} 各 {top_votes} 票），请务必核对逐字稿颁奖环节实际宣布的得主或向用户确认。"
                )
            awards.append({
                "category": header,
                "winner": " / ".join(winners) if winners else "（无有效票）",
                "top_votes": top_votes,
                "tie": is_tie,
                "ranking": [{"option": opt, "votes": cnt} for opt, cnt in ranked],
            })
        elif any(k in header for k in ("记住", "喜欢", "建议", "印象", "收获")):
            if values:
                extra_feedback[header] = values

    if not awards:
        warnings.append("表头中未找到包含“最佳”字样的投票列，请人工核对表头结构。")

    return {
        "file": path.name,
        "total_ballots": len(data_rows),
        "awards": awards,
        "audience_mentions": extra_feedback,
        "warnings": warnings,
        "note": "投票表仅代表线上回收结果；若逐字稿颁奖环节现场宣布的结果与表格有出入（如截止后补票或平票决选），以现场实际颁奖或用户确认为准。",
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="统计头马例会最佳投票 Excel / CSV")
    ap.add_argument("vote_file", help="腾讯问卷或表单导出的投票结果（.xlsx / .csv）")
    args = ap.parse_args(argv)

    path = Path(args.vote_file).expanduser().resolve()
    if not path.exists():
        print(json.dumps({"error": f"找不到投票文件：{path}"}, ensure_ascii=False), file=sys.stderr)
        return 1
    try:
        result = tally(path)
    except Exception as exc:
        print(json.dumps({"error": f"读取投票文件失败：{exc}"}, ensure_ascii=False), file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
