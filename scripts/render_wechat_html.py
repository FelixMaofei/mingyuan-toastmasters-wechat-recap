#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Super AI Lab 例会回顾一键公众号排版器（清爽白底 · 头马蓝红标准风）。

仅依赖 Python 3 标准库（Windows / macOS 零配置运行）：
- 自动识别 `# XXX期回顾 | ...` 作为公众号标题（不重复塞进正文）；
- 自动将 `## 01 环节｜副标题` 排成清爽好读的头马蓝红章节样式（兼容微信深色模式）；
- 自动内嵌本地配图（大图在有 Pillow 或 macOS sips 时自动内存压缩至公众号秒传尺寸，不改原图）；
- 自动把 `[配图：俱乐部固定宣传尾图]` 替换为内置的最新「头马识途」俱乐部官方尾图；
- 自动把尚未配图的 `[配图：具体图注]` 转为醒目的黄色传图提示条，并剥离文末“备选标题/摘要/待确认项”等内部备注。

用法：
    python3 scripts/render_wechat_html.py "第252期例会回顾.md"
    python3 scripts/render_wechat_html.py "第252期例会回顾.md" --out "第252期-一键复制到公众号.html" --summary "一句话公众号摘要"
"""
from __future__ import annotations

import argparse
import base64
import html
import io
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_FOOTER_IMAGE = SKILL_DIR / "assets" / "club-footer.jpg"

COLORS = {
    "blue": "#004165",       # Toastmasters Loyal Blue
    "maroon": "#772432",     # Toastmasters True Maroon
    "gray": "#A9B2B1",       # Toastmasters Cool Gray
    "yellow": "#F2DF74",     # Toastmasters Happy Yellow
    "text": "#333333",       # 正文深灰（兼容微信深色模式自动反色）
    "muted": "#7A8288",      # 图注与辅助说明
    "rule": "#D5DFE5",       # 章节细分隔线
    "quote_bg": "#F7F9FA",   # 引用浅底
    "ph_bg": "#FFF9DB",      # 待传图提示底色
}

HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
CHAPTER_RE = re.compile(r"^(\d{2})\s+(.+?)(?:\s*[｜|]\s*(.+))?$")
IMAGE_RE = re.compile(r'^!\[([^\]]*)\]\(\s*(<[^>]+>|.+?)(?:\s+["“]([^"”]+)["”])?\s*\)\s*$')
PLACEHOLDER_RE = re.compile(r"^[\[【]\s*配图\s*[:：]\s*(.+?)\s*[\]】]$")
FOOTER_KEYWORDS = ("俱乐部固定宣传尾图", "固定宣传尾图", "俱乐部宣传尾图", "俱乐部尾图", "固定尾图")
HR_RE = re.compile(r"^\s*([-*_])(\s*\1){2,}\s*$")
UL_RE = re.compile(r"^\s*[-*+•·]\s+(.*)$")
OL_RE = re.compile(r"^\s*(\d{1,2})(?:[.)）]\s+|、\s*)(.*)$")
QUOTE_RE = re.compile(r"^\s*>\s?(.*)$")

INTERNAL_SECTION_RE = re.compile(
    r"^(备选标题|公众号摘要|文章摘要|推文摘要|待确认项|待确认清单|自检清单|交付说明|状态说明)(?:与.+|及.+)?$"
)
INLINE_META_LINE_RE = re.compile(
    r"^\*{0,2}(备选标题[12一二]?|公众号摘要|摘要|当前状态)\*{0,2}\s*[:：]\s*(.+)$"
)


def parse_front_matter(text: str) -> tuple[dict[str, str], str]:
    meta: dict[str, str] = {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta, text
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end = idx
            break
    if end is None:
        return meta, text
    for raw in lines[1:end]:
        m = re.match(r"^\s*([^:：#]+?)\s*[:：]\s*(.*)$", raw)
        if not m:
            continue
        k, v = m.group(1).strip().lower(), m.group(2).strip().strip("\"'")
        if k in ("title", "标题"):
            meta["title"] = v
        elif k in ("summary", "摘要", "公众号摘要"):
            meta["summary"] = v
        elif k in ("alt_titles", "备选标题"):
            meta["alt_titles"] = v
        elif k in ("author", "作者", "文字"):
            meta["author"] = v
        elif k in ("editor", "编辑", "排版"):
            meta["editor"] = v
        elif k in ("footer", "尾图"):
            meta["footer"] = v
    return meta, "\n".join(lines[end + 1:])


def extract_internal_meta_and_clean_body(body: str, meta: dict[str, str]) -> tuple[str, list[str], list[str]]:
    """剥离文首/文末附带的“备选标题 / 公众号摘要 / 待确认项”等编辑辅助段落，提取到顶部工具栏展示。"""
    alt_titles: list[str] = [meta["alt_titles"]] if meta.get("alt_titles") else []
    pending_notes: list[str] = []
    kept_lines: list[str] = []

    lines = body.splitlines()
    mode = "body"  # body | alt | summary | pending | skip

    for line in lines:
        s = line.strip()
        hm = HEADING_RE.match(s)
        if hm:
            h_title = re.sub(r"[*`]", "", hm.group(2)).strip()
            if INTERNAL_SECTION_RE.match(h_title):
                if "备选标题" in h_title and "摘要" in h_title:
                    mode = "alt_and_summary"
                elif "备选标题" in h_title:
                    mode = "alt"
                elif "摘要" in h_title:
                    mode = "summary"
                elif "待确认" in h_title:
                    mode = "pending"
                else:
                    mode = "skip"
                continue
            else:
                mode = "body"

        im = INLINE_META_LINE_RE.match(s)
        if im:
            label, val = im.group(1), im.group(2).strip()
            if "备选标题" in label:
                alt_titles.append(val)
                continue
            if "摘要" in label:
                if not meta.get("summary"):
                    meta["summary"] = val
                continue
            if "当前状态" in label:
                continue

        if mode != "body":
            if not s or HR_RE.match(s):
                continue
            cleaned_item = re.sub(r"^[-*+•·\d.)）、\s]+", "", s).strip()
            if not cleaned_item:
                continue
            if mode == "alt":
                alt_titles.append(cleaned_item)
            elif mode == "summary":
                if not meta.get("summary"):
                    meta["summary"] = cleaned_item
            elif mode == "alt_and_summary":
                if "摘要" in cleaned_item and ("：" in cleaned_item or ":" in cleaned_item):
                    meta["summary"] = re.split(r"[:：]", cleaned_item, maxsplit=1)[1].strip()
                else:
                    alt_titles.append(cleaned_item)
            elif mode == "pending":
                pending_notes.append(cleaned_item)
            continue

        kept_lines.append(line)

    clean_body = "\n".join(kept_lines).strip()
    for match in re.findall(r"【[^】]*待确认[^】]*】", clean_body):
        if match not in pending_notes:
            pending_notes.append(f"正文含待确认标记：{match}")

    return clean_body, alt_titles, pending_notes


def compress_image_bytes(path: Path, max_bytes: int = 1800 * 1024) -> tuple[bytes, str]:
    """返回 (图片字节, mime)。超过 1.8MB 时优先用 Pillow 或 macOS sips 压缩副本，绝不修改原图。"""
    raw = path.read_bytes()
    mime = mimetypes.guess_type(path.name)[0] or "image/jpeg"
    if len(raw) <= max_bytes:
        return raw, mime

    # 1) 尝试 Pillow
    try:
        from PIL import Image, ImageOps  # type: ignore
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "L"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                if "A" in im.getbands():
                    bg.paste(im, mask=im.split()[-1])
                else:
                    bg.paste(im)
                im = bg
            elif im.mode == "L":
                im = im.convert("RGB")
            im.thumbnail((1600, 2400))
            buf = io.BytesIO()
            im.save(buf, format="JPEG", quality=85, optimize=True)
            return buf.getvalue(), "image/jpeg"
    except Exception:
        pass

    # 2) 尝试 macOS sips
    sips_bin = shutil.which("sips")
    if sips_bin:
        with tempfile.TemporaryDirectory() as tmpdir:
            out_jpg = Path(tmpdir) / "compressed.jpg"
            res = subprocess.run(
                [sips_bin, "-Z", "1600", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(path), "--out", str(out_jpg)],
                capture_output=True,
                text=True,
            )
            if res.returncode == 0 and out_jpg.exists():
                return out_jpg.read_bytes(), "image/jpeg"

    return raw, mime


def encode_image_data_uri(path: Path, warnings: list[str]) -> str:
    data, mime = compress_image_bytes(path)
    mb = len(data) / (1024 * 1024)
    if mb > 4.5:
        warnings.append(f"图片 {path.name} 体积较大（{mb:.1f} MB），若粘贴到公众号上传较慢，建议手动上传该图。")
    b64 = base64.b64encode(data).decode("ascii")
    return f"data:{mime};base64,{b64}"


def format_inline(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(
        r"\*\*(.+?)\*\*",
        rf'<strong style="color:{COLORS["maroon"]};font-weight:700;">\1</strong>',
        escaped,
    )
    escaped = re.sub(
        r"`([^`]+)`",
        r'<span style="color:#004165;font-weight:600;">\1</span>',
        escaped,
    )
    return escaped


def parse_blocks(body: str) -> list[tuple]:
    blocks: list[tuple] = []
    lines = body.splitlines()
    buf: list[str] = []

    def flush_para():
        if not buf:
            return
        joined = "\n".join(buf).strip()
        buf.clear()
        if joined:
            blocks.append(("para", joined))

    i = 0
    while i < len(lines):
        raw = lines[i].rstrip()
        s = raw.strip()
        if not s:
            flush_para()
            i += 1
            continue
        if HR_RE.match(s):
            flush_para()
            blocks.append(("hr",))
            i += 1
            continue
        hm = HEADING_RE.match(s)
        if hm:
            flush_para()
            blocks.append(("heading", len(hm.group(1)), hm.group(2).strip()))
            i += 1
            continue
        pm = PLACEHOLDER_RE.match(s)
        if pm:
            flush_para()
            label = pm.group(1).strip()
            if any(k in label for k in FOOTER_KEYWORDS):
                blocks.append(("club_footer",))
            else:
                blocks.append(("placeholder", label))
            i += 1
            continue
        im = IMAGE_RE.match(s)
        if im:
            flush_para()
            caption = (im.group(3) or im.group(1) or "").strip()
            src = im.group(2).strip().strip("<>")
            if any(k in caption for k in FOOTER_KEYWORDS) or "推文尾图" in src or "club-footer" in src:
                blocks.append(("club_footer", src))
            else:
                blocks.append(("image", src, caption))
            i += 1
            continue
        if QUOTE_RE.match(raw):
            flush_para()
            qlines: list[str] = []
            while i < len(lines) and QUOTE_RE.match(lines[i]):
                q = QUOTE_RE.match(lines[i]).group(1).strip()
                if q:
                    qlines.append(q)
                i += 1
            if qlines:
                blocks.append(("quote", qlines))
            continue
        if UL_RE.match(raw) or OL_RE.match(raw):
            flush_para()
            kind = "ul" if UL_RE.match(raw) else "ol"
            items: list[tuple[str | None, str]] = []
            while i < len(lines):
                cur = lines[i]
                mu, mo = UL_RE.match(cur), OL_RE.match(cur)
                if kind == "ul" and mu and not HR_RE.match(cur.strip()):
                    items.append((None, mu.group(1).strip()))
                elif kind == "ol" and mo:
                    items.append((mo.group(1), mo.group(2).strip()))
                else:
                    break
                i += 1
            blocks.append((kind, items))
            continue

        buf.append(s)
        i += 1

    flush_para()
    return blocks


def is_closing_signoff_text(text: str) -> bool:
    return ("每周三都在这里" in text) or ("Super AI Lab头马俱乐部" in text and "例会回顾" in text)


def render_article_html(
    blocks: list[tuple],
    md_dir: Path,
    embed_images: bool,
    auto_footer: bool,
    custom_footer: Path | None,
    warnings: list[str],
) -> tuple[str, dict]:
    html_parts: list[str] = []
    img_count = 0
    placeholder_count = 0
    has_footer = False

    p_style = (
        f"margin:0 8px 15px;font-size:15px;line-height:1.85;"
        f"letter-spacing:1px;color:{COLORS['text']};text-align:justify;"
    )
    blank_p = '<p style="margin:0 8px;font-size:15px;line-height:1.85;"><br></p>'

    def render_divider() -> str:
        return (
            '<p style="margin:24px 8px 18px;text-align:center;font-size:12px;line-height:1.5;letter-spacing:8px;">'
            f'<span style="color:{COLORS["blue"]};">●</span>'
            f'<span style="color:{COLORS["maroon"]};">●</span>'
            f'<span style="color:{COLORS["gray"]};">●</span></p>'
        )

    def render_footer_block(override_src: str | None = None) -> str:
        nonlocal has_footer, img_count
        has_footer = True
        footer_path = custom_footer
        if override_src:
            candidate = Path(override_src).expanduser()
            if not candidate.is_absolute():
                candidate = (md_dir / candidate).resolve()
            if candidate.exists():
                footer_path = candidate
        if footer_path is None or not footer_path.exists():
            footer_path = DEFAULT_FOOTER_IMAGE

        if not footer_path.exists():
            warnings.append("未找到内置俱乐部宣传尾图 assets/club-footer.jpg，已留出提示条。")
            return (
                f'<p data-tm-ph="1" style="margin:18px 8px;padding:10px 12px;background-color:{COLORS["ph_bg"]};'
                f'border:1px dashed {COLORS["maroon"]};color:{COLORS["maroon"]};font-size:14px;text-align:center;">'
                '【此处插入：俱乐部固定宣传尾图】</p>'
            )

        img_count += 1
        src_attr = encode_image_data_uri(footer_path, warnings) if embed_images else footer_path.as_posix()
        return (
            f'{blank_p}'
            f'<p data-tm-img="{img_count}" data-tm-name="俱乐部固定宣传尾图" '
            f'style="margin:8px 8px 12px;text-align:center;">'
            f'<img src="{html.escape(src_attr, quote=True)}" alt="Super AI Lab头马俱乐部" '
            f'style="max-width:100%;height:auto;vertical-align:top;border-radius:4px;"></p>'
        )

    idx = 0
    while idx < len(blocks):
        b = blocks[idx]
        kind = b[0]

        if kind == "heading":
            level, text = b[1], b[2]
            cm = CHAPTER_RE.match(text) if level <= 2 else None
            if cm:
                num, sec_name, sub = cm.group(1), cm.group(2).strip(), (cm.group(3) or "").strip()
                if sub:
                    html_parts.append(
                        f'<p style="margin:30px 8px 4px;font-size:13px;line-height:1.4;letter-spacing:1.5px;'
                        f'font-weight:700;color:{COLORS["maroon"]};">{html.escape(num)} · {format_inline(sec_name)}</p>'
                        f'<h2 style="margin:0 8px 16px;padding:0 0 8px;border-bottom:1.5px solid {COLORS["rule"]};'
                        f'font-size:18px;line-height:1.5;letter-spacing:1px;font-weight:700;color:{COLORS["blue"]};">'
                        f'{format_inline(sub)}</h2>'
                    )
                else:
                    html_parts.append(
                        f'<h2 style="margin:30px 8px 16px;padding:0 0 8px;border-bottom:1.5px solid {COLORS["rule"]};'
                        f'font-size:18px;line-height:1.5;letter-spacing:1px;font-weight:700;color:{COLORS["blue"]};">'
                        f'<span style="color:{COLORS["maroon"]};margin-right:8px;">{html.escape(num)}</span>'
                        f'{format_inline(sec_name)}</h2>'
                    )
            elif level <= 2:
                html_parts.append(
                    f'<h2 style="margin:28px 8px 14px;padding:0 0 6px 10px;border-left:4px solid {COLORS["maroon"]};'
                    f'font-size:18px;line-height:1.5;letter-spacing:1px;font-weight:700;color:{COLORS["blue"]};">'
                    f'{format_inline(text)}</h2>'
                )
            else:
                html_parts.append(
                    f'<h3 style="margin:22px 8px 10px;font-size:16px;line-height:1.5;letter-spacing:1px;'
                    f'font-weight:700;color:{COLORS["maroon"]};">{format_inline(text)}</h3>'
                )

        elif kind == "para":
            raw_p = b[1]
            sub_lines = [ln.strip() for ln in raw_p.splitlines() if ln.strip()]
            if is_closing_signoff_text(raw_p):
                # 组合成片尾固定温暖落款（若紧挨下一段也是落款则合并）
                sign_lines = list(sub_lines)
                if idx + 1 < len(blocks) and blocks[idx + 1][0] == "para" and is_closing_signoff_text(blocks[idx + 1][1]):
                    sign_lines.extend(ln.strip() for ln in blocks[idx + 1][1].splitlines() if ln.strip())
                    idx += 1
                html_parts.append(render_divider())
                for s_idx, sl in enumerate(sign_lines):
                    if s_idx == 0 and "每周三" in sl:
                        html_parts.append(
                            f'<p style="margin:0 8px 6px;text-align:center;font-size:15px;line-height:1.75;'
                            f'letter-spacing:1px;font-weight:700;color:{COLORS["blue"]};">{format_inline(sl)}</p>'
                        )
                    else:
                        html_parts.append(
                            f'<p style="margin:0 8px 12px;text-align:center;font-size:13px;line-height:1.7;'
                            f'letter-spacing:1px;color:{COLORS["muted"]};">{format_inline(sl)}</p>'
                        )
            else:
                for sl in sub_lines:
                    html_parts.append(f'<p style="{p_style}">{format_inline(sl)}</p>')

        elif kind == "quote":
            q_inner = "".join(
                f'<p style="margin:0 0 {0 if k == len(b[1]) - 1 else 8}px;font-size:14.5px;line-height:1.8;'
                f'letter-spacing:1px;color:#555555;text-align:justify;">{format_inline(q)}</p>'
                for k, q in enumerate(b[1])
            )
            html_parts.append(
                f'<section style="margin:0 8px 15px;padding:10px 14px;background-color:{COLORS["quote_bg"]};'
                f'border-left:3px solid {COLORS["maroon"]};">{q_inner}</section>'
            )

        elif kind in ("ul", "ol"):
            for n, (num, item_txt) in enumerate(b[1], 1):
                if kind == "ul":
                    prefix = f'<span style="color:{COLORS["blue"]};font-weight:700;">• </span>'
                else:
                    prefix = f'<span style="color:{COLORS["maroon"]};font-weight:700;">{html.escape(num or str(n))}. </span>'
                html_parts.append(f'<p style="{p_style}">{prefix}{format_inline(item_txt)}</p>')

        elif kind == "hr":
            html_parts.append(render_divider())

        elif kind == "placeholder":
            placeholder_count += 1
            label = b[1]
            html_parts.append(
                f'<p data-tm-ph="1" style="margin:16px 8px;padding:10px 12px;background-color:{COLORS["ph_bg"]};'
                f'border:1px dashed {COLORS["maroon"]};border-radius:4px;color:{COLORS["maroon"]};'
                f'font-size:13.5px;line-height:1.6;text-align:center;">'
                f'【此处插入配图 {placeholder_count}：{html.escape(label)}】</p>'
            )

        elif kind == "image":
            src, caption = b[1], b[2]
            if re.match(r"^(https?:)?//", src) or src.startswith("data:"):
                img_count += 1
                html_parts.append(
                    f'<p data-tm-img="{img_count}" data-tm-name="{html.escape(caption or "配图", quote=True)}" '
                    f'style="margin:18px 8px 6px;text-align:center;">'
                    f'<img src="{html.escape(src, quote=True)}" alt="{html.escape(caption, quote=True)}" '
                    f'style="max-width:100%;height:auto;vertical-align:top;border-radius:4px;"></p>'
                )
                if caption:
                    html_parts.append(
                        f'<p style="margin:0 8px 16px;font-size:12.5px;line-height:1.6;letter-spacing:0.5px;'
                        f'color:{COLORS["muted"]};text-align:center;">{format_inline(caption)}</p>'
                    )
            else:
                img_path = Path(os.path.expanduser(src))
                if not img_path.is_absolute():
                    img_path = (md_dir / img_path).resolve()
                if not img_path.exists():
                    placeholder_count += 1
                    warnings.append(f"找不到本地配图「{src}」，已转为黄色传图提示条。")
                    html_parts.append(
                        f'<p data-tm-ph="1" style="margin:16px 8px;padding:10px 12px;background-color:{COLORS["ph_bg"]};'
                        f'border:1px dashed {COLORS["maroon"]};border-radius:4px;color:{COLORS["maroon"]};'
                        f'font-size:13.5px;line-height:1.6;text-align:center;">'
                        f'【此处插入配图：{html.escape(caption or src)}】</p>'
                    )
                else:
                    img_count += 1
                    src_attr = encode_image_data_uri(img_path, warnings) if embed_images else img_path.name
                    html_parts.append(
                        f'<p data-tm-img="{img_count}" data-tm-name="{html.escape(caption or img_path.name, quote=True)}" '
                        f'style="margin:18px 8px 6px;text-align:center;">'
                        f'<img src="{html.escape(src_attr, quote=True)}" alt="{html.escape(caption or img_path.name, quote=True)}" '
                        f'style="max-width:100%;height:auto;vertical-align:top;border-radius:4px;"></p>'
                    )
                    if caption:
                        html_parts.append(
                            f'<p style="margin:0 8px 16px;font-size:12.5px;line-height:1.6;letter-spacing:0.5px;'
                            f'color:{COLORS["muted"]};text-align:center;">{format_inline(caption)}</p>'
                        )

        elif kind == "club_footer":
            override = b[1] if len(b) > 1 else None
            html_parts.append(render_footer_block(override))

        idx += 1

    if auto_footer and not has_footer:
        html_parts.append(render_footer_block(None))

    stats = {
        "embedded_images": img_count,
        "placeholders": placeholder_count,
        "club_footer_attached": has_footer,
    }
    return "\n".join(html_parts), stats


PAGE_TEMPLATE = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{page_title} · 一键复制到公众号</title>
<style>
:root {{ color-scheme: light; }}
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  background: #EEF1F4;
  color: #222;
  font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
}}
.wrap {{ max-width: 760px; margin: 0 auto; padding: 20px 16px 56px; }}
.panel {{
  background: #fff;
  border: 1px solid #D5DFE5;
  border-top: 4px solid #004165;
  border-radius: 10px;
  padding: 16px 18px;
  margin-bottom: 20px;
  box-shadow: 0 4px 16px rgba(0, 40, 65, 0.06);
}}
.eyebrow {{ margin: 0 0 6px; font-size: 12px; font-weight: 700; color: #772432; letter-spacing: 1px; }}
.ttl {{ margin: 0 0 6px; font-size: 18px; line-height: 1.45; font-weight: 700; color: #004165; }}
.meta-box {{ margin: 8px 0 12px; padding: 8px 12px; background: #F7F9FA; border-radius: 6px; font-size: 13px; line-height: 1.65; color: #4A5560; }}
.actions {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-top: 10px; }}
button {{
  border: 1px solid #004165;
  border-radius: 6px;
  padding: 8px 14px;
  font: inherit;
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  background: #fff;
  color: #004165;
  transition: all 0.15s ease;
}}
button:hover {{ background: #F0F5F8; }}
button.primary {{ background: #004165; color: #fff; }}
button.primary:hover {{ background: #00304C; }}
#status {{ margin: 10px 0 0; font-size: 13px; font-weight: 600; color: #057A55; min-height: 18px; }}
.steps {{ margin: 10px 0 0; padding-left: 20px; font-size: 13px; line-height: 1.75; color: #4A5560; }}
.warn {{
  margin: 12px 0 0;
  padding: 10px 12px;
  background: #FFF8D6;
  border-left: 3px solid #772432;
  border-radius: 4px;
  font-size: 13px;
  line-height: 1.7;
  color: #5C3C00;
}}
.phone {{
  width: 390px;
  max-width: 100%;
  margin: 0 auto;
  background: #fff;
  border-radius: 14px;
  box-shadow: 0 8px 28px rgba(0, 40, 65, 0.10);
  padding: 22px 14px 32px;
}}
.phone-tag {{ margin: 0 0 14px; font-size: 11px; color: #9AA3A8; text-align: center; letter-spacing: 1px; }}
.preview-title {{ margin: 0 8px 18px; font-size: 21px; line-height: 1.4; font-weight: 700; color: #1A1A1A; }}
</style>
</head>
<body>
<main class="wrap">
  <section class="panel" aria-label="一键复制操作栏">
    <p class="eyebrow">SUPER AI LAB · 公众号一键复制预览页</p>
    <p class="ttl">{page_title}</p>
    {meta_html}
    <div class="actions">
      <button id="btn-copy-title" type="button">1. 复制标题</button>
      {summary_btn}
      <button id="btn-copy-full" type="button" class="primary">{main_btn_label}</button>
      <button id="btn-copy-ph" type="button">备用：仅复制文字与图片留位</button>
    </div>
    <p id="status" role="status" aria-live="polite"></p>
    <ol class="steps">
      <li>打开微信公众号后台新建图文，点上方<strong>「1. 复制标题」</strong>贴入公众号标题栏。</li>
      <li>点蓝色主按钮<strong>「{main_btn_label}」</strong>，到公众号正文编辑区直接按 <code>Ctrl+V</code>（Mac 按 <code>⌘+V</code>）粘贴。</li>
      <li>{step3_tip}</li>
    </ol>
    {warn_html}
  </section>

  <div class="phone">
    <p class="phone-tag">手机阅读效果预览（白底标准风 · 兼容微信深色模式）</p>
    <h1 class="preview-title">{page_title}</h1>
    <article id="wechat-body">
{body_html}
    </article>
  </div>
</main>
<script>
const ARTICLE_TITLE = {js_title};
const ARTICLE_SUMMARY = {js_summary};
const PH_STYLE = {js_ph_style};
const statusEl = document.getElementById('status');
function say(msg) {{ statusEl.textContent = msg; }}

function buildCopyNode(mode) {{
  const clone = document.getElementById('wechat-body').cloneNode(true);
  const liveImgs = document.querySelectorAll('#wechat-body img');
  clone.querySelectorAll('img').forEach(function(img, i) {{
    if (liveImgs[i]) img.setAttribute('src', liveImgs[i].src);
  }});
  if (mode === 'placeholder') {{
    clone.querySelectorAll('[data-tm-img]').forEach(function(p) {{
      const ph = document.createElement('p');
      ph.setAttribute('style', PH_STYLE);
      ph.textContent = '【此处插入图 ' + p.getAttribute('data-tm-img') + '：' + (p.getAttribute('data-tm-name') || '') + '】';
      p.replaceWith(ph);
    }});
  }}
  clone.querySelectorAll('*').forEach(function(el) {{
    Array.from(el.attributes).forEach(function(attr) {{
      if (attr.name.indexOf('data-tm') === 0) el.removeAttribute(attr.name);
    }});
  }});
  return clone;
}}

function copyViaEvent(htmlText, plainText) {{
  let ok = false;
  function handler(e) {{
    if (!e.clipboardData) return;
    if (htmlText !== null) e.clipboardData.setData('text/html', htmlText);
    e.clipboardData.setData('text/plain', plainText);
    e.preventDefault();
    ok = true;
  }}
  document.addEventListener('copy', handler);
  try {{ document.execCommand('copy'); }} catch (err) {{}}
  document.removeEventListener('copy', handler);
  return ok;
}}

function fallbackExecCopy(htmlText, plainText) {{
  const box = document.createElement('div');
  box.setAttribute('contenteditable', 'true');
  box.style.cssText = 'position:fixed;left:-9999px;top:0;width:375px;';
  if (htmlText !== null) box.innerHTML = htmlText;
  else box.textContent = plainText;
  document.body.appendChild(box);
  const sel = window.getSelection();
  const range = document.createRange();
  range.selectNodeContents(box);
  sel.removeAllRanges();
  sel.addRange(range);
  let ok = false;
  try {{ ok = document.execCommand('copy'); }} catch (err) {{}}
  sel.removeAllRanges();
  box.remove();
  return ok;
}}

async function copyRich(node, successMsg) {{
  const htmlText = node.innerHTML;
  const plainText = node.innerText || node.textContent;
  if (copyViaEvent(htmlText, plainText)) {{ say(successMsg); return; }}
  if (navigator.clipboard && window.ClipboardItem) {{
    try {{
      await navigator.clipboard.write([new ClipboardItem({{
        'text/html': new Blob([htmlText], {{ type: 'text/html' }}),
        'text/plain': new Blob([plainText], {{ type: 'text/plain' }})
      }})]);
      say(successMsg);
      return;
    }} catch (err) {{}}
  }}
  say(fallbackExecCopy(htmlText, plainText) ? successMsg : '自动复制未成功，请直接选中下方手机框内的正文复制');
}}

async function copyPlain(text, successMsg) {{
  if (copyViaEvent(null, text)) {{ say(successMsg); return; }}
  if (navigator.clipboard) {{
    try {{ await navigator.clipboard.writeText(text); say(successMsg); return; }} catch (err) {{}}
  }}
  say(fallbackExecCopy(null, text) ? successMsg : '复制未成功，请手动选中复制');
}}

document.getElementById('btn-copy-title').addEventListener('click', function() {{
  copyPlain(ARTICLE_TITLE, '✅ 已复制标题，可直接粘贴到公众号标题栏');
}});
const sumBtn = document.getElementById('btn-copy-summary');
if (sumBtn) {{
  sumBtn.addEventListener('click', function() {{
    copyPlain(ARTICLE_SUMMARY, '✅ 已复制公众号摘要（60字以内）');
  }});
}}
document.getElementById('btn-copy-full').addEventListener('click', function() {{
  copyRich(buildCopyNode('full'), '✅ 已复制完整排版正文（含内嵌图片与俱乐部宣传尾图），去公众号正文区粘贴并等待图片上传完成即可');
}});
document.getElementById('btn-copy-ph').addEventListener('click', function() {{
  copyRich(buildCopyNode('placeholder'), '✅ 已复制纯排版文字（所有图片均转为黄色提示条，方便在公众号后台手动逐张传图）');
}});
</script>
</body>
</html>
"""


def build_wechat_page(
    md_path: Path,
    out_path: Path,
    summary_arg: str | None = None,
    link_images: bool = False,
    no_footer: bool = False,
    footer_arg: str | None = None,
) -> dict:
    raw = md_path.read_text(encoding="utf-8-sig")
    meta, body = parse_front_matter(raw)
    if summary_arg:
        meta["summary"] = summary_arg.strip()

    clean_body, alt_titles, pending_notes = extract_internal_meta_and_clean_body(body, meta)
    blocks = parse_blocks(clean_body)
    warnings: list[str] = list(pending_notes)

    title = meta.get("title", "").strip()
    if blocks and blocks[0][0] == "heading" and blocks[0][1] == 1:
        if not title:
            title = blocks[0][2]
        blocks = blocks[1:]
    if not title:
        title = md_path.stem
        warnings.append("源稿开头未检测到 `# 一级标题`，已暂用文件名作为标题。")

    custom_footer = None
    if footer_arg or meta.get("footer"):
        fp = Path(os.path.expanduser(footer_arg or meta["footer"]))
        if not fp.is_absolute():
            fp = (md_path.parent / fp).resolve()
        custom_footer = fp

    body_html, stats = render_article_html(
        blocks=blocks,
        md_dir=md_path.parent.resolve(),
        embed_images=not link_images,
        auto_footer=not no_footer,
        custom_footer=custom_footer,
        warnings=warnings,
    )

    visible_text = re.sub(r"<[^>]+>", "", body_html)
    if "**" in visible_text:
        warnings.append("正文中仍有未闭合的 `**` 星号，请检查加粗格式是否成对。")
    if "![" in visible_text:
        warnings.append("正文中仍有未解析的 `![` 图片语法，请确保图片独占一行且括号闭合。")

    summary = meta.get("summary", "").strip()
    meta_lines: list[str] = []
    if alt_titles:
        meta_lines.append("<strong>备选标题：</strong>" + " ／ ".join(html.escape(t) for t in alt_titles))
    if summary:
        meta_lines.append("<strong>公众号摘要：</strong>" + html.escape(summary))
    meta_html = f'<div class="meta-box">{"<br>".join(meta_lines)}</div>' if meta_lines else ""

    summary_btn = '<button id="btn-copy-summary" type="button">2. 复制摘要</button>' if summary else ""
    main_btn_num = "3. " if summary else "2. "
    main_btn_label = f"{main_btn_num}一键复制正文（含图片与俱乐部尾图）"

    if stats["placeholders"] > 0:
        step3_tip = (
            f"俱乐部宣传尾图已自动带入文末；正文中留有 {stats['placeholders']} 处黄色配图提示框，"
            "粘贴进公众号后，在黄色提示位置上传对应现场照片并删掉提示行即可。"
        )
    else:
        step3_tip = "所有现场配图与俱乐部宣传尾图均已内嵌，粘贴后等待公众号自动上传完毕（几秒钟），手机预览无误即可保存草稿。"

    warn_html = ""
    if warnings:
        warn_html = '<div class="warn"><strong>发稿前请留意：</strong><br>' + "<br>".join(html.escape(w) for w in warnings) + "</div>"

    ph_style = (
        f"margin:16px 8px;padding:10px 12px;background-color:{COLORS['ph_bg']};"
        f"border:1px dashed {COLORS['maroon']};border-radius:4px;color:{COLORS['maroon']};"
        "font-size:13.5px;line-height:1.6;text-align:center;"
    )

    full_html = PAGE_TEMPLATE.format(
        page_title=html.escape(title),
        meta_html=meta_html,
        summary_btn=summary_btn,
        main_btn_label=html.escape(main_btn_label),
        step3_tip=step3_tip,
        warn_html=warn_html,
        body_html=body_html,
        js_title=json.dumps(title, ensure_ascii=False),
        js_summary=json.dumps(summary, ensure_ascii=False),
        js_ph_style=json.dumps(ph_style, ensure_ascii=False),
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(full_html, encoding="utf-8")

    return {
        "output": str(out_path.resolve()),
        "title": title,
        "alt_titles": alt_titles,
        "summary": summary,
        "embedded_images": stats["embedded_images"],
        "placeholders": stats["placeholders"],
        "club_footer_attached": stats["club_footer_attached"],
        "warnings": warnings,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="将 Super AI Lab 例会回顾 Markdown 一键生成可粘贴进微信公众号的 HTML")
    ap.add_argument("markdown", help="例会回顾 Markdown 文件路径（.md）")
    ap.add_argument("--out", help="输出 HTML 文件路径（默认在同目录生成 <原文件名>-一键复制到公众号.html）")
    ap.add_argument("--summary", help="可选：公众号 60 字以内摘要（若 Markdown 内已写会自动提取）")
    ap.add_argument("--footer", help="可选：指定自定义宣传尾图路径（默认使用内置最新俱乐部尾图）")
    ap.add_argument("--no-footer", action="store_true", help="不自动附加俱乐部固定宣传尾图")
    ap.add_argument("--link-images", action="store_true", help="图片不转为内嵌 base64（仅本地调试用）")
    args = ap.parse_args(argv)

    md_path = Path(os.path.expanduser(args.markdown)).resolve()
    if not md_path.exists():
        print(json.dumps({"error": f"找不到 Markdown 源稿：{md_path}"}, ensure_ascii=False), file=sys.stderr)
        return 1

    out_path = (
        Path(os.path.expanduser(args.out)).resolve()
        if args.out
        else md_path.with_name(f"{md_path.stem}-一键复制到公众号.html")
    )
    result = build_wechat_page(
        md_path=md_path,
        out_path=out_path,
        summary_arg=args.summary,
        link_images=args.link_images,
        no_footer=args.no_footer,
        footer_arg=args.footer,
    )
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
