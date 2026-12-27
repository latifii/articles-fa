#!/usr/bin/env python3
"""
X-Only Article Queue & Viral Scoring Engine for articles-fa.
Manages discovered X (Twitter) Articles and long-form viral posts in Personal Development
and AI, scores them by live X engagement (Bookmarks, Likes, Views, Bookmark-to-Like ratio),
deduplicates against published/rejected articles, and exports structured data for chat widgets.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import re
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SOURCES_PATH = DATA_DIR / "sources.json"
ARTICLES_PATH = DATA_DIR / "articles.json"
QUEUE_PATH = DATA_DIR / "queue.json"


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalize_url(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    parsed = urllib.parse.urlsplit(url)
    netloc = parsed.netloc.lower().removeprefix("www.")
    if netloc == "twitter.com":
        netloc = "x.com"
    path = parsed.path.rstrip("/") or "/"
    return urllib.parse.urlunsplit(("https", netloc, path, "", ""))


def normalize_title(title: str) -> str:
    title = html.unescape(title or "").lower()
    title = re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", title)
    return re.sub(r"\s+", " ", title).strip()


def make_id(url: str) -> str:
    return hashlib.sha1(normalize_url(url).encode("utf-8")).hexdigest()[:10]


def parse_metric(val: Any) -> int:
    """Parse X shorthand counts like '12.4K', '1.2M', '8,420', or ints."""
    if val is None or val == "":
        return 0
    if isinstance(val, (int, float)):
        return int(val)
    s = str(val).strip().upper().replace(",", "").replace(" ", "")
    m = re.match(r"^([\d.]+)([KMB]?)$", s)
    if not m:
        digits = re.sub(r"[^\d]", "", s)
        return int(digits) if digits else 0
    num = float(m.group(1))
    suffix = m.group(2)
    mult = {"": 1, "K": 1_000, "M": 1_000_000, "B": 1_000_000_000}[suffix]
    return int(num * mult)


def format_metric(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M".replace(".0M", "M")
    if n >= 1_000:
        return f"{n / 1_000:.1f}K".replace(".0K", "K")
    return str(n)


def score_x_article(item: dict[str, Any], sources_cfg: dict[str, Any]) -> tuple[int, list[str]]:
    """
    Score an X Article / long-form post (1-100) for Persian X bookmark virality.
    Heavily rewards Bookmarks, Bookmark-to-Like ratio, native X Articles, and top creators.
    """
    score = 35
    reasons: list[str] = []

    likes = parse_metric(item.get("likes"))
    bookmarks = parse_metric(item.get("bookmarks"))
    views = parse_metric(item.get("views"))
    is_article = bool(item.get("is_x_article", True))

    if is_article:
        score += 12
        reasons.append("مقاله بلند X Article")

    # Bookmarks are the #1 signal for translation demand
    if bookmarks >= 10_000:
        score += 24
        reasons.append(f"بسیار بوکمارک‌خور ({format_metric(bookmarks)} بوکمارک)")
    elif bookmarks >= 3_000:
        score += 19
        reasons.append(f"بوکمارک بالا ({format_metric(bookmarks)})")
    elif bookmarks >= 800:
        score += 14
        reasons.append(f"{format_metric(bookmarks)} بوکمارک")
    elif bookmarks >= 200:
        score += 8

    # Bookmark-to-Like ratio bonus (> 0.5 means ultra-saveable reference content)
    if likes > 100 and bookmarks > 0:
        ratio = bookmarks / likes
        if ratio >= 0.7:
            score += 10
            reasons.append("نسبت بوکمارک به لایک عالی")
        elif ratio >= 0.4:
            score += 6

    # Likes / Views signal
    if likes >= 15_000:
        score += 14
        reasons.append(f"وایرال ({format_metric(likes)} لایک)")
    elif likes >= 4_000:
        score += 10
        reasons.append(f"محبوب ({format_metric(likes)} لایک)")
    elif likes >= 1_000:
        score += 6
    elif likes >= 300:
        score += 3

    if views >= 1_000_000:
        score += 8
        reasons.append(f"{format_metric(views)} بازدید")
    elif views >= 250_000:
        score += 4

    # Curated creator authority bonus
    handle = (item.get("author_handle") or "").lower().lstrip("@")
    cat_cfg = (sources_cfg.get("x_sources") or {}).get(item.get("category", ""), {})
    for acc in cat_cfg.get("accounts", []):
        if acc["handle"].lower().lstrip("@") == handle:
            if acc.get("priority") == "high":
                score += 10
                reasons.append("نویسنده تراز اول X")
            else:
                score += 6
                reasons.append("نویسنده منتخب X")
            break

    # Hook patterns in title
    title_l = (item.get("title") or "").lower()
    hooks = [p.lower() for p in sources_cfg.get("hook_patterns", [])]
    if any(h in title_l for h in hooks):
        score += 6
        reasons.append("تیتر جذاب")

    # Log-scale tiebreaker
    if likes > 0:
        score += min(4, int(math.log10(likes + 1)))

    return max(1, min(100, score)), reasons


def get_published_signatures() -> tuple[set[str], set[str]]:
    articles_data = load_json(ARTICLES_PATH, {"articles": []})
    urls: set[str] = set()
    titles: set[str] = set()
    for art in articles_data.get("articles", []):
        if art.get("source_url"):
            urls.add(normalize_url(art["source_url"]))
        if art.get("original_title"):
            titles.add(normalize_title(art["original_title"]))
        if art.get("title"):
            titles.add(normalize_title(art["title"]))
    return urls, titles


def sync_published_into_queue(queue_data: dict[str, Any]) -> None:
    pub_urls, pub_titles = get_published_signatures()
    for item in queue_data.get("items", []):
        if normalize_url(item.get("url", "")) in pub_urls or normalize_title(item.get("title", "")) in pub_titles:
            item["status"] = "published"


def parse_x_date(date_str: str | None, now: datetime) -> datetime | None:
    """Parse X date formats like 'Dec 19, 2026', '2026-12-19', 'Dec 19', '3d', '5h'."""
    if not date_str:
        return None
    s = str(date_str).strip()
    if not s:
        return None
    # Relative X strings like '2h', '5d'
    m_rel = re.match(r"^(\d+)\s*([hdm])$", s.lower())
    if m_rel:
        val, unit = int(m_rel.group(1)), m_rel.group(2)
        if unit == "d":
            return now - timedelta(days=val)
        if unit == "h":
            return now - timedelta(hours=val)
        if unit == "m":
            return now - timedelta(minutes=val)
    # ISO YYYY-MM-DD
    m_iso = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m_iso:
        try:
            return datetime.strptime(m_iso.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    # 'Dec 19, 2026' or 'December 19, 2026'
    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y", "%b %d"):
        try:
            dt = datetime.strptime(s, fmt)
            if fmt == "%b %d":
                dt = dt.replace(year=now.year)
                if dt.replace(tzinfo=timezone.utc) > now + timedelta(days=2):
                    dt = dt.replace(year=now.year - 1)
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    return None


def is_within_max_age(date_str: str | None, max_age_days: int, now: datetime) -> bool:
    if max_age_days <= 0:
        return True
    dt = parse_x_date(date_str, now)
    if dt is None:
        return True
    return (now - dt).days <= max_age_days


def upsert_items(raw_items: list[dict[str, Any]], max_age_days: int | None = None) -> tuple[int, int, int]:
    sources_cfg = load_json(SOURCES_PATH, {})
    if max_age_days is None:
        max_age_days = int((sources_cfg.get("discovery_rules") or {}).get("max_age_days", 30))
    queue_data = load_json(QUEUE_PATH, {"updated_at": None, "items": []})
    sync_published_into_queue(queue_data)

    pub_urls, pub_titles = get_published_signatures()
    by_id = {i["id"]: i for i in queue_data.get("items", [])}
    by_title = {normalize_title(i.get("title", "")): i["id"] for i in queue_data.get("items", [])}
    now_dt = datetime.now(timezone.utc)
    now = now_dt.isoformat()

    added = 0
    updated = 0
    skipped_old = 0

    for raw in raw_items:
        url = normalize_url(raw.get("url", ""))
        title = (raw.get("title") or "").strip()
        if not url or not title:
            continue
        if "x.com/" not in url:
            continue

        pub_raw = (raw.get("published_at") or raw.get("date") or "").strip() or None
        if not is_within_max_age(pub_raw, max_age_days, now_dt):
            skipped_old += 1
            continue

        item_id = make_id(url)
        norm_t = normalize_title(title)
        is_pub = (url in pub_urls) or (norm_t in pub_titles)

        likes = parse_metric(raw.get("likes"))
        bookmarks = parse_metric(raw.get("bookmarks"))
        views = parse_metric(raw.get("views"))
        reposts = parse_metric(raw.get("reposts"))
        category = raw.get("category") if raw.get("category") in ("personal-dev", "ai") else "personal-dev"
        handle = (raw.get("author_handle") or raw.get("handle") or "").strip()
        if handle and not handle.startswith("@"):
            handle = "@" + handle

        candidate = {
            "id": item_id,
            "url": url,
            "title": title,
            "title_fa": (raw.get("title_fa") or "").strip(),
            "summary_fa": (raw.get("summary_fa") or raw.get("summary") or "").strip(),
            "author": (raw.get("author") or handle or "X Creator").strip(),
            "author_handle": handle,
            "category": category,
            "is_x_article": bool(raw.get("is_x_article", True)),
            "published_at": (raw.get("published_at") or raw.get("date") or "").strip() or None,
            "likes": likes,
            "bookmarks": bookmarks,
            "views": views,
            "reposts": reposts,
            "discovered_at": now,
        }
        score, reasons = score_x_article(candidate, sources_cfg)
        candidate["score"] = int(raw["score"]) if raw.get("score") else score
        candidate["score_reasons"] = raw.get("score_reasons") or reasons

        if item_id in by_id:
            ex = by_id[item_id]
            if ex.get("status") == "rejected":
                continue
            ex["status"] = "published" if is_pub else ex.get("status", "queued")
            ex["likes"] = max(parse_metric(ex.get("likes")), likes)
            ex["bookmarks"] = max(parse_metric(ex.get("bookmarks")), bookmarks)
            ex["views"] = max(parse_metric(ex.get("views")), views)
            ex["reposts"] = max(parse_metric(ex.get("reposts")), reposts)
            if candidate["title_fa"]:
                ex["title_fa"] = candidate["title_fa"]
            if candidate["summary_fa"]:
                ex["summary_fa"] = candidate["summary_fa"]
            new_score, new_reasons = score_x_article(ex, sources_cfg)
            ex["score"] = max(int(ex.get("score", 0)), new_score)
            ex["score_reasons"] = new_reasons
            updated += 1
        elif norm_t in by_title:
            continue
        else:
            candidate["status"] = "published" if is_pub else "queued"
            by_id[item_id] = candidate
            by_title[norm_t] = item_id
            if not is_pub:
                added += 1

    all_items = sorted(
        by_id.values(),
        key=lambda x: (x.get("status") != "queued", -int(x.get("score", 0)), -parse_metric(x.get("bookmarks"))),
    )
    queue_data["updated_at"] = now
    queue_data["items"] = all_items
    save_json(QUEUE_PATH, queue_data)
    return added, updated, skipped_old


def cmd_plan(args: argparse.Namespace) -> int:
    sources_cfg = load_json(SOURCES_PATH, {})
    max_age = args.days if args.days is not None else int((sources_cfg.get("discovery_rules") or {}).get("max_age_days", 30))
    since_date = (datetime.now(timezone.utc) - timedelta(days=max_age)).strftime("%Y-%m-%d")
    x_cfg = sources_cfg.get("x_sources", {})
    cats = ["personal-dev", "ai"] if args.category == "all" else [args.category]
    plan: dict[str, Any] = {"max_age_days": max_age, "since_date": since_date, "categories": {}}
    for c in cats:
        cat_data = json.loads(json.dumps(x_cfg.get(c, {})))
        for sq in cat_data.get("search_queries", []):
            q_with_since = f"{sq['query']} since:{since_date}"
            sq["query"] = q_with_since
            sq["url"] = f"https://x.com/search?q={urllib.parse.quote(q_with_since, safe='')}&src=typed_query&f=top"
        plan["categories"][c] = cat_data

    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    print(f"📅 بازه زمانی مجاز: فقط {max_age} روز اخیر (از {since_date} به بعد)")
    for c in cats:
        label = "🧠 توسعه فردی" if c == "personal-dev" else "🤖 هوش مصنوعی"
        print(f"\n{label}")
        print("-" * 64)
        print("اکانت‌های اولویت‌دار:")
        for acc in plan["categories"][c].get("accounts", []):
            art_tag = " [تب Articles]" if acc.get("has_articles_tab") else ""
            print(f"  - {acc['handle']} ({acc['name']}){art_tag}")
        print("لینک‌های جستجوی X (محدود به ۳۰ روز اخیر):")
        for sq in plan["categories"][c].get("search_queries", []):
            print(f"  - {sq['label']}:")
            print(f"    {sq['url']}")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    sources_cfg = load_json(SOURCES_PATH, {})
    max_age = args.days if args.days is not None else int((sources_cfg.get("discovery_rules") or {}).get("max_age_days", 30))
    now_dt = datetime.now(timezone.utc)
    queue_data = load_json(QUEUE_PATH, {"updated_at": None, "items": []})
    sync_published_into_queue(queue_data)
    items = [
        i
        for i in queue_data.get("items", [])
        if i.get("status") == args.status
        and (args.status != "queued" or is_within_max_age(i.get("published_at"), max_age, now_dt))
    ]
    if args.category != "all":
        items = [i for i in items if i.get("category") == args.category]

    items.sort(key=lambda x: (-int(x.get("score", 0)), -parse_metric(x.get("bookmarks")), -parse_metric(x.get("likes"))))

    if args.category == "all":
        half = max(1, args.limit // 2)
        pd = [i for i in items if i.get("category") == "personal-dev"][:half]
        ai = [i for i in items if i.get("category") == "ai"][: max(1, args.limit - len(pd))]
        selected = pd + ai
    else:
        selected = items[: args.limit]

    if args.json:
        print(json.dumps({"total": len(items), "items": selected}, ensure_ascii=False, indent=2))
        return 0

    if not selected:
        print(f"هیچ مقاله X با وضعیت '{args.status}' در صف نیست.")
        return 0

    idx = 1
    for cat_key, heading in [("personal-dev", "🧠 توسعه فردی (X)"), ("ai", "🤖 هوش مصنوعی (X)")]:
        grp = [i for i in selected if i.get("category") == cat_key]
        if not grp:
            continue
        print(f"\n{heading}")
        print("-" * 72)
        for item in grp:
            stats = []
            if item.get("bookmarks"):
                stats.append(f"🔖 {format_metric(parse_metric(item['bookmarks']))}")
            if item.get("likes"):
                stats.append(f"❤️ {format_metric(parse_metric(item['likes']))}")
            if item.get("views"):
                stats.append(f"👁️ {format_metric(parse_metric(item['views']))}")
            stat_line = " | ".join(stats) or "آمار ثبت نشده"
            print(f"{idx}. [{item['score']}/100] {item['title']}")
            if item.get("title_fa"):
                print(f"   فارسی: {item['title_fa']}")
            print(f"   ID: {item['id']} | {item['author']} ({item.get('author_handle', '')}) | {stat_line}")
            print(f"   لینک: {item['url']}")
            idx += 1
    return 0


def cmd_import(args: argparse.Namespace) -> int:
    path = Path(args.import_json)
    if not path.exists():
        print(f"❌ فایل پیدا نشد: {path}", file=sys.stderr)
        return 1
    payload = json.loads(path.read_text(encoding="utf-8"))
    raw_items = payload if isinstance(payload, list) else payload.get("items", [])
    added, updated, skipped_old = upsert_items(raw_items, max_age_days=args.days)
    print(f"✅ ایمپورت انجام شد: {added} مقاله جدید اضافه، {updated} به‌روزرسانی، {skipped_old} مورد قدیمی‌تر از بازه زمانی حذف شد.")
    return 0


def cmd_add(args: argparse.Namespace) -> int:
    raw = {
        "url": args.url,
        "title": args.title,
        "title_fa": args.title_fa or "",
        "summary_fa": args.summary_fa or "",
        "author": args.author or args.handle or "X Creator",
        "author_handle": args.handle or "",
        "category": args.category,
        "likes": args.likes,
        "bookmarks": args.bookmarks,
        "views": args.views,
        "reposts": args.reposts,
        "published_at": args.date,
        "is_x_article": not args.not_article,
    }
    added, updated, skipped_old = upsert_items([raw], max_age_days=args.days)
    if skipped_old:
        print(f"⚠️ این مقاله قدیمی‌تر از بازه ۳۰ روز اخیر است و اضافه نشد: {args.title}")
        return 0
    print(f"✅ ذخیره شد ({added} جدید، {updated} به‌روزرسانی): {args.title}")
    return 0


def cmd_set_status(item_id: str, status: str) -> int:
    queue_data = load_json(QUEUE_PATH, {"updated_at": None, "items": []})
    for item in queue_data.get("items", []):
        if item["id"] == item_id:
            item["status"] = status
            queue_data["updated_at"] = datetime.now(timezone.utc).isoformat()
            save_json(QUEUE_PATH, queue_data)
            print(f"✅ وضعیت مقاله {item_id} ({item['title']}) به '{status}' تغییر یافت.")
            return 0
    print(f"❌ شناسه‌ای با نام {item_id} پیدا نشد.", file=sys.stderr)
    return 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="X-only viral article queue & scoring CLI for articles-fa")
    p.add_argument("--category", choices=["all", "personal-dev", "ai"], default="all")
    p.add_argument("--limit", type=int, default=10)
    p.add_argument("--days", type=int, default=None, help="Max article age in days (default: 30 from sources.json; 0 disables)")
    p.add_argument("--status", choices=["queued", "in_progress", "published", "rejected"], default="queued")
    p.add_argument("--plan", action="store_true", help="Show curated X accounts & search URLs to scan")
    p.add_argument("--list", action="store_true", help="List queued X articles")
    p.add_argument("--import-json", metavar="FILE", help="Batch-import discovered X articles from JSON")
    p.add_argument("--add", action="store_true", help="Add a single X article to the queue")
    p.add_argument("--url", help="X article/post URL")
    p.add_argument("--title", help="Original English title")
    p.add_argument("--title-fa", help="Persian title")
    p.add_argument("--summary-fa", help="1-2 line Persian summary")
    p.add_argument("--author", help="Author display name")
    p.add_argument("--handle", help="X handle e.g. @thedankoe")
    p.add_argument("--likes", default="0")
    p.add_argument("--bookmarks", default="0")
    p.add_argument("--views", default="0")
    p.add_argument("--reposts", default="0")
    p.add_argument("--date", help="Published date YYYY-MM-DD")
    p.add_argument("--not-article", action="store_true", help="Mark as normal thread/post instead of X Article")
    p.add_argument("--reject", metavar="ID", help="Mark an X article as rejected")
    p.add_argument("--requeue", metavar="ID", help="Move an item back to queued")
    p.add_argument("--json", action="store_true", help="Output JSON")
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if args.plan:
        return cmd_plan(args)
    if args.reject:
        return cmd_set_status(args.reject, "rejected")
    if args.requeue:
        return cmd_set_status(args.requeue, "queued")
    if args.import_json:
        return cmd_import(args)
    if args.add:
        if not args.url or not args.title or args.category == "all":
            parser.error("--add requires --url, --title, and --category (personal-dev or ai)")
        return cmd_add(args)
    return cmd_list(args)


if __name__ == "__main__":
    raise SystemExit(main())
