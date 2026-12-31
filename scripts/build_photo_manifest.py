#!/usr/bin/env python3
"""Build a deterministic photo manifest and contact sheet without identity inference."""

from __future__ import annotations

import argparse
import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import sys
from typing import Any

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:  # pragma: no cover - dependency failure path
    print(json.dumps({
        "status": "skipped_no_pillow",
        "message": "当前 Python 环境未安装 Pillow，跳过缩略图总表生成；请直接按原图文件名与拍摄时间查看挑图即可。"
    }, ensure_ascii=False))
    raise SystemExit(0)


SUPPORTED_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tif", ".tiff"}
FILENAME_TIME_RE = re.compile(r"(?<!\d)(20\d{12})(?!\d)")


class ManifestError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def natural_key(path: Path) -> list[Any]:
    return [int(part) if part.isdigit() else part.casefold() for part in re.split(r"(\d+)", path.name)]


def normalize_exif_datetime(value: Any) -> str | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text, fmt).isoformat(timespec="seconds")
        except ValueError:
            pass
    return None


def filename_datetime(path: Path) -> str | None:
    match = FILENAME_TIME_RE.search(path.stem)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(1), "%Y%m%d%H%M%S").isoformat(timespec="seconds")
    except ValueError:
        return None


def inspect_photo(path: Path, root: Path, photo_id: str) -> tuple[dict[str, Any], Image.Image | None]:
    item: dict[str, Any] = {
        "photo_id": photo_id,
        "file_name": path.name,
        "relative_path": path.relative_to(root).as_posix(),
        "sha256": sha256_file(path),
        "size_bytes": path.stat().st_size,
        "width": None,
        "height": None,
        "orientation": None,
        "format": None,
        "captured_at": None,
        "captured_at_source": None,
        "mtime_iso": datetime.fromtimestamp(path.stat().st_mtime).astimezone().isoformat(timespec="seconds"),
        "status": "ok",
        "error": "",
    }
    thumbnail = None
    try:
        with Image.open(path) as image:
            exif = image.getexif()
            captured = normalize_exif_datetime(exif.get(36867) or exif.get(306))
            if captured:
                item["captured_at"] = captured
                item["captured_at_source"] = "exif"
            else:
                captured = filename_datetime(path)
                if captured:
                    item["captured_at"] = captured
                    item["captured_at_source"] = "filename"
            transposed = ImageOps.exif_transpose(image)
            item["width"], item["height"] = transposed.size
            item["orientation"] = "landscape" if transposed.width > transposed.height else (
                "portrait" if transposed.height > transposed.width else "square"
            )
            item["format"] = image.format or path.suffix.lstrip(".").upper()
            thumbnail = transposed.convert("RGB").copy()
    except Exception as exc:  # keep inventory useful when one file is damaged
        item["status"] = "error"
        item["error"] = f"{type(exc).__name__}: {exc}"
    return item, thumbnail


def render_contact_sheet(
    records: list[dict[str, Any]],
    thumbnails: list[Image.Image | None],
    destination: Path,
    columns: int,
    thumb_width: int,
    thumb_height: int,
) -> None:
    label_height = 42
    gutter = 16
    rows = max(1, math.ceil(len(records) / columns))
    canvas_width = gutter + columns * (thumb_width + gutter)
    canvas_height = gutter + rows * (thumb_height + label_height + gutter)
    canvas = Image.new("RGB", (canvas_width, canvas_height), "#f4f1e8")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default()

    for index, record in enumerate(records):
        row, column = divmod(index, columns)
        x = gutter + column * (thumb_width + gutter)
        y = gutter + row * (thumb_height + label_height + gutter)
        draw.rectangle((x, y, x + thumb_width, y + thumb_height), fill="#d8d4c9", outline="#77736a")
        thumbnail = thumbnails[index]
        if thumbnail is not None:
            fitted = ImageOps.contain(thumbnail, (thumb_width, thumb_height))
            offset_x = x + (thumb_width - fitted.width) // 2
            offset_y = y + (thumb_height - fitted.height) // 2
            canvas.paste(fitted, (offset_x, offset_y))
        width = record.get("width") or "?"
        height = record.get("height") or "?"
        label = f"{record['photo_id']}  {width}x{height}  {record['status']}"
        draw.text((x + 4, y + thumb_height + 5), label, fill="#222222", font=font)
        suffix = Path(record["file_name"]).suffix.lower().lstrip(".")
        draw.text((x + 4, y + thumb_height + 21), f"{suffix}  {record['size_bytes']} bytes", fill="#555555", font=font)

    destination.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(destination, format="JPEG", quality=90, optimize=True)


def write_tsv(path: Path, records: list[dict[str, Any]]) -> None:
    fields = [
        "photo_id", "file_name", "relative_path", "sha256", "size_bytes", "width", "height",
        "orientation", "format", "captured_at", "captured_at_source", "mtime_iso", "status", "error",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, dialect="excel-tab", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inventory meeting photos and create a labeled contact sheet.")
    parser.add_argument("photo_dir", type=Path, help="原始照片目录")
    parser.add_argument("--output-dir", type=Path, help="输出目录，默认 <photo_dir>/_analysis")
    parser.add_argument("--prefix", default="photo", help="输出文件前缀，如 237")
    parser.add_argument("--recursive", action="store_true", help="递归扫描子目录；自动忽略 _analysis")
    parser.add_argument("--columns", type=int, default=4, help="contact sheet 列数，默认 4")
    parser.add_argument("--thumb-width", type=int, default=320, help="缩略图宽度，默认 320")
    parser.add_argument("--thumb-height", type=int, default=220, help="缩略图高度，默认 220")
    args = parser.parse_args()

    photo_dir = args.photo_dir.expanduser().resolve()
    if not photo_dir.is_dir():
        raise ManifestError(f"照片目录不存在：{photo_dir}")
    if args.columns < 1 or args.thumb_width < 80 or args.thumb_height < 80:
        raise ManifestError("columns 必须大于 0，缩略图宽高必须至少 80")

    output_dir = (args.output_dir.expanduser().resolve() if args.output_dir else photo_dir / "_analysis")
    output_dir.mkdir(parents=True, exist_ok=True)
    iterator = photo_dir.rglob("*") if args.recursive else photo_dir.iterdir()
    candidates = [
        path for path in iterator
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_SUFFIXES
        and "_analysis" not in path.relative_to(photo_dir).parts
    ]
    candidates.sort(key=natural_key)
    if not candidates:
        raise ManifestError(f"没有找到支持的图片：{photo_dir}")

    records: list[dict[str, Any]] = []
    thumbnails: list[Image.Image | None] = []
    for index, path in enumerate(candidates, start=1):
        item, thumbnail = inspect_photo(path, photo_dir, f"P{index:03d}")
        records.append(item)
        thumbnails.append(thumbnail)

    prefix = re.sub(r"[^0-9A-Za-z_-]+", "-", args.prefix.strip()).strip("-") or "photo"
    json_path = output_dir / f"{prefix}-photo-manifest.json"
    tsv_path = output_dir / f"{prefix}-photo-manifest.tsv"
    sheet_path = output_dir / f"{prefix}-photo-contact-sheet.jpg"
    json_path.write_text(
        json.dumps({"source_dir": str(photo_dir), "photo_count": len(records), "photos": records}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    write_tsv(tsv_path, records)
    render_contact_sheet(records, thumbnails, sheet_path, args.columns, args.thumb_width, args.thumb_height)

    errors = sum(record["status"] != "ok" for record in records)
    print(f"Photos: {len(records)} ({errors} error(s))")
    print(f"Manifest JSON: {json_path}")
    print(f"Manifest TSV: {tsv_path}")
    print(f"Contact sheet: {sheet_path}")
    return 1 if errors else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ManifestError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
