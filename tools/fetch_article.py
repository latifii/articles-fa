#!/usr/bin/env python3
"""
Scaffold a translation workspace (drafts/<slug>/article.json) from a queued X Article ID
or direct X URL, and download a list of X image URLs (pbs.twimg.com) into <slug>/images/.
"""

from __future__ import annotations

import argparse
import html
import json
import mimetypes
import re
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
QUEUE_PATH = ROOT / "data" / "queue.json"
DRAFTS_DIR = ROOT / "drafts"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


def slugify(text: str) -> str:
    s = html.unescape(text or "").lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    s = re.sub(r"-{2,}", "-", s)
    return s[:64].strip("-") or "x-article"


def lookup_queue_item(item_id: str) -> dict[str, Any] | None:
    if not QUEUE_PATH.exists():
        return None
    data = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    for item in data.get("items", []):
        if item.get("id") == item_id:
            return item
    return None


def mark_in_progress(item_id: str) -> None:
    if not QUEUE_PATH.exists():
        return
    data = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
    changed = False
    for item in data.get("items", []):
        if item.get("id") == item_id and item.get("status") == "queued":
            item["status"] = "in_progress"
            changed = True
    if changed:
        data["updated_at"] = datetime.now(timezone.utc).isoformat()
        QUEUE_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def download_images(urls: list[str], out_dir: Path) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[str] = []
    idx = 1
    for url in urls:
        url = url.strip()
        if not url:
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                ctype = (resp.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                if not ctype.startswith("image/"):
                    continue
                data = resp.read()
                if len(data) < 5_000:
                    continue
                ext = mimetypes.guess_extension(ctype) or ".jpg"
                if ext == ".jpe":
                    ext = ".jpg"
                fname = f"img_{idx:02d}{ext}"
                (out_dir / fname).write_bytes(data)
                saved.append(f"images/{fname}")
                idx += 1
        except Exception as exc:
            print(f"⚠️ خطا در دانلود تصویر {url}: {exc}", file=sys.stderr)
    return saved


def main() -> int:
    p = argparse.ArgumentParser(description="Scaffold draft & download X images for an X Article")
    p.add_argument("target", help="Queue ID or X article URL")
    p.add_argument("--slug", help="Target URL slug folder name")
    p.add_argument("--category", choices=["personal-dev", "ai"], help="Override category")
    p.add_argument("--images", nargs="*", default=[], help="X image URLs (pbs.twimg.com) to download")
    p.add_argument("--images-file", help="Text file with one image URL per line")
    args = p.parse_args()

    q_item = None
    url = args.target
    if not url.startswith("http"):
        q_item = lookup_queue_item(args.target)
        if not q_item:
            print(f"❌ شناسه '{args.target}' در data/queue.json پیدا نشد.", file=sys.stderr)
            return 1
        url = q_item["url"]
        mark_in_progress(q_item["id"])

    orig_title = (q_item or {}).get("title") or "Untitled X Article"
    author = (q_item or {}).get("author") or "X Creator"
    handle = (q_item or {}).get("author_handle") or ""
    category = args.category or (q_item or {}).get("category") or "personal-dev"
    slug = args.slug or slugify(orig_title)

    img_urls = list(args.images)
    if args.images_file:
        img_urls.extend(Path(args.images_file).read_text(encoding="utf-8").splitlines())

    saved_imgs = download_images(img_urls, ROOT / slug / "images") if img_urls else []

    draft_dir = DRAFTS_DIR / slug
    draft_dir.mkdir(parents=True, exist_ok=True)

    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    theme = "tech" if category == "ai" else "warm"
    badge = "هوش مصنوعی و ایجنت‌ها" if category == "ai" else "توسعه فردی و ذهنیت"

    skeleton = {
        "slug": slug,
        "queue_id": (q_item or {}).get("id", ""),
        "title": (q_item or {}).get("title_fa") or "TODO: عنوان فارسی جذاب و دقیق",
        "original_title": orig_title,
        "category": category,
        "theme": theme,
        "badge": badge,
        "author": author,
        "author_handle": handle,
        "source_url": url,
        "source_label": "مطالعه نسخه اصلی در X",
        "read_time": "۱۵ دقیقه مطالعه",
        "date_fa": "TODO: تاریخ فارسی",
        "date_iso": today_iso,
        "summary": (q_item or {}).get("summary_fa") or "TODO: خلاصه ۲ خطی جذاب برای صفحه اصلی و سئو",
        "cover_image": f"./{slug}/{saved_imgs[0]}" if saved_imgs else f"./{slug}/images/img_01.jpg",
        "image_count": len(saved_imgs),
        "toc": [{"id": "sec-1", "title": "TODO: بخش اول"}],
        "body_html": "<p>TODO: متن ترجمه‌شده فارسی</p>",
        "x_posts": {
            "single_tweet": "TODO: توییت تکی بوکمارک‌خور + {{URL}}",
            "thread": ["TODO: توییت ۱ (هوک)", "TODO: توییت ۲", "TODO: توییت ۳ + {{URL}}"],
            "quote_tweet": "TODO: توییت کوتاه نقل‌قولی + {{URL}}",
        },
    }

    out_path = draft_dir / "article.json"
    if not out_path.exists():
        out_path.write_text(json.dumps(skeleton, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"✅ پیش‌نویس آماده شد: drafts/{slug}/article.json")
    print(f"   لینک X: {url}")
    if saved_imgs:
        print(f"   تصاویر دانلودشده: {len(saved_imgs)} در {slug}/images/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
