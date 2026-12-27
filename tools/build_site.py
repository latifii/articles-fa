#!/usr/bin/env python3
"""
Rebuild index.html (with category filter pills for Personal Dev & AI) and sitemap.xml
from data/articles.json.
"""

from __future__ import annotations

import html
import json
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
ARTICLES_PATH = ROOT / "data" / "articles.json"
INDEX_PATH = ROOT / "index.html"
SITEMAP_PATH = ROOT / "sitemap.xml"

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def to_fa_num(n: int | str) -> str:
    return str(n).translate(FA_DIGITS)


def esc(val: str) -> str:
    return html.escape(val or "", quote=True)


def render_card(art: dict[str, Any]) -> str:
    slug = esc(art["slug"])
    title = esc(art["title"])
    summary = esc(art["summary"])
    badge = esc(art.get("badge") or ("هوش مصنوعی" if art.get("category") == "ai" else "توسعه فردی"))
    author = esc(art.get("author", ""))
    read_time = esc(art.get("read_time", ""))
    date_fa = esc(art.get("date_fa", ""))
    category = esc(art.get("category", "personal-dev"))
    img_count = int(art.get("image_count") or 0)
    cover = esc(art.get("cover_image") or f"./{art['slug']}/images/img_01.jpg")
    cat_label = "هوش مصنوعی" if category == "ai" else "توسعه فردی"
    badge_class = "badge badge-ai" if category == "ai" else "badge badge-pd"
    img_note = f" · شامل {to_fa_num(img_count)} تصویر" if img_count > 0 else ""

    if cover:
        thumb_html = f"""        <div class="card-thumb">
          <img src="{cover}" alt="{title}" loading="lazy" />
        </div>"""
    else:
        thumb_html = f"""        <div class="card-thumb card-thumb-placeholder">
          <span>{cat_label}</span>
        </div>"""

    return f"""      <a class="card" href="./{slug}/" data-category="{category}">
{thumb_html}
        <div class="card-body">
          <div>
            <div class="card-meta">
              <span class="{badge_class}">{badge}</span>
              <span>نویسنده: {author}</span>
              <span>· {read_time}</span>
            </div>
            <h3>{title}</h3>
            <p>{summary}</p>
          </div>
          <div class="card-footer">
            <span style="color: var(--text-muted);">{date_fa}{img_note}</span>
            <span class="read-more">
              <span>مطالعه مقاله</span>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 12H5"/><path d="m12 19-7-7 7-7"/></svg>
            </span>
          </div>
        </div>
      </a>"""


def render_index(data: dict[str, Any]) -> str:
    site = data["site"]
    articles = data.get("articles", [])
    base_url = site["base_url"].rstrip("/")
    repo_url = site["repo_url"]
    ga_id = site["ga_id"]

    total = len(articles)
    pd_count = sum(1 for a in articles if a.get("category") == "personal-dev")
    ai_count = sum(1 for a in articles if a.get("category") == "ai")

    og_img = f"{base_url}/fix-your-life-in-1-day/images/img_01.jpg"
    if articles and articles[0].get("cover_image"):
        rel = articles[0]["cover_image"].lstrip("./")
        og_img = f"{base_url}/{rel}"

    cards_html = "\n\n".join(render_card(a) for a in articles)

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
  <script async src="https://www.googletagmanager.com/gtag/js?id={esc(ga_id)}"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', '{esc(ga_id)}');
  </script>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{esc(site['title'])}</title>
  <meta name="description" content="{esc(site['description'])}" />
  <link rel="canonical" href="{base_url}/" />
  <meta property="og:type" content="website" />
  <meta property="og:title" content="{esc(site['title'])}" />
  <meta property="og:description" content="{esc(site['description'])}" />
  <meta property="og:url" content="{base_url}/" />
  <meta property="og:image" content="{esc(og_img)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(site['title'])}" />
  <meta name="twitter:description" content="{esc(site['description'])}" />
  <meta name="twitter:image" content="{esc(og_img)}" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
  <style>
    :root {{
      --bg: #f8f7f4;
      --surface: #ffffff;
      --surface-soft: #f3f1ec;
      --text: #1c1e26;
      --text-muted: #58606e;
      --border: #e3dfd6;
      --accent: #b45309;
      --accent-soft: #fef3c7;
      --badge-bg: #f5efe6;
      --badge-text: #92400e;
      --badge-ai-bg: #eef2ff;
      --badge-ai-text: #254edb;
      --star: #eab308;
      --shadow: 0 10px 30px rgba(24, 24, 27, 0.06);
      --shadow-hover: 0 16px 38px rgba(24, 24, 27, 0.11);
    }}

    [data-theme="dark"] {{
      --bg: #0f1116;
      --surface: #171a22;
      --surface-soft: #1f232e;
      --text: #e8eaef;
      --text-muted: #9ca3b3;
      --border: #2c3240;
      --accent: #f59e0b;
      --accent-soft: #2a2114;
      --badge-bg: #292218;
      --badge-text: #fbbf24;
      --badge-ai-bg: #1c2a46;
      --badge-ai-text: #8bb8ff;
      --star: #facc15;
      --shadow: 0 12px 34px rgba(0, 0, 0, 0.4);
      --shadow-hover: 0 18px 42px rgba(0, 0, 0, 0.55);
    }}

    * {{ box-sizing: border-box; }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Vazirmatn", Tahoma, "Segoe UI", sans-serif;
      line-height: 1.9;
      transition: background 0.25s ease, color 0.25s ease;
    }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 100;
      background: color-mix(in srgb, var(--surface) 84%, transparent);
      backdrop-filter: blur(14px);
      -webkit-backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--border);
    }}

    .topbar-inner {{
      max-width: 920px;
      height: 56px;
      margin: 0 auto;
      padding: 0 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}

    .brand {{
      display: inline-flex;
      align-items: center;
      gap: 9px;
      font-size: 15px;
      font-weight: 800;
      color: var(--text);
      text-decoration: none;
    }}

    .brand-dot {{
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: var(--accent);
      display: inline-block;
    }}

    .topbar-actions {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}

    .gh-pill {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 13px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--text);
      font-size: 13px;
      font-weight: 700;
      text-decoration: none;
      transition: all 0.15s ease;
    }}

    .gh-pill:hover {{
      border-color: var(--accent);
      color: var(--accent);
      background: var(--surface);
    }}

    .gh-pill svg {{
      width: 15px;
      height: 15px;
      flex-shrink: 0;
    }}

    .star-icon {{
      color: var(--star);
    }}

    .icon-btn {{
      width: 38px;
      height: 38px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      border-radius: 50%;
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-muted);
      cursor: pointer;
      transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease, transform 0.12s ease;
    }}

    .icon-btn:hover {{
      background: var(--surface-soft);
      border-color: var(--border);
      color: var(--accent);
    }}

    .icon-btn:active {{
      transform: scale(0.94);
    }}

    .icon-btn svg {{
      width: 19px;
      height: 19px;
      display: block;
    }}

    .icon-btn .icon-moon {{ display: block; }}
    .icon-btn .icon-sun {{ display: none; }}
    [data-theme="dark"] .icon-btn .icon-moon {{ display: none; }}
    [data-theme="dark"] .icon-btn .icon-sun {{ display: block; }}

    .container {{
      max-width: 920px;
      margin: 0 auto;
      padding: 36px 20px 80px;
    }}

    .hero {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 22px;
      padding: 32px 34px;
      margin-bottom: 28px;
      box-shadow: var(--shadow);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 20px;
    }}

    .hero-text {{
      flex: 1 1 420px;
    }}

    .hero-tag {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 12.5px;
      font-weight: 700;
      padding: 4px 12px;
      border-radius: 999px;
      background: var(--badge-bg);
      color: var(--badge-text);
      margin-bottom: 12px;
    }}

    .hero h1 {{
      margin: 0 0 10px;
      font-size: clamp(1.55rem, 3vw, 2.05rem);
      font-weight: 800;
      line-height: 1.45;
    }}

    .hero p {{
      margin: 0;
      color: var(--text-muted);
      font-size: 15.5px;
      max-width: 56ch;
    }}

    .hero-cta {{
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      gap: 8px;
    }}

    .star-cta {{
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 10px 18px;
      border-radius: 12px;
      border: 1px solid color-mix(in srgb, var(--accent) 40%, var(--border));
      background: var(--accent-soft);
      color: var(--text);
      font-size: 14px;
      font-weight: 700;
      text-decoration: none;
      transition: transform 0.15s ease, border-color 0.15s ease;
    }}

    .star-cta:hover {{
      transform: translateY(-1px);
      border-color: var(--accent);
    }}

    .filter-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 18px;
      padding: 0 4px;
    }}

    .filter-pills {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    .filter-btn {{
      font-family: inherit;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 7px 15px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-muted);
      font-size: 13.5px;
      font-weight: 700;
      cursor: pointer;
      transition: all 0.15s ease;
    }}

    .filter-btn:hover {{
      border-color: var(--accent);
      color: var(--text);
    }}

    .filter-btn.active {{
      background: var(--accent);
      border-color: var(--accent);
      color: #ffffff;
    }}

    .filter-count {{
      font-size: 11.5px;
      padding: 1px 7px;
      border-radius: 999px;
      background: color-mix(in srgb, var(--text) 10%, transparent);
    }}

    .filter-btn.active .filter-count {{
      background: rgba(255, 255, 255, 0.22);
      color: #ffffff;
    }}

    .count-pill {{
      font-size: 12.5px;
      font-weight: 700;
      padding: 3px 11px;
      border-radius: 999px;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      color: var(--text-muted);
    }}

    .cards {{
      display: grid;
      gap: 20px;
    }}

    .card {{
      display: grid;
      grid-template-columns: 270px 1fr;
      text-decoration: none;
      color: inherit;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 18px;
      overflow: hidden;
      box-shadow: var(--shadow);
      transition: transform 0.18s ease, border-color 0.18s ease, box-shadow 0.18s ease;
    }}

    .card.hidden {{
      display: none;
    }}

    .card:hover {{
      transform: translateY(-3px);
      border-color: var(--accent);
      box-shadow: var(--shadow-hover);
    }}

    .card-thumb {{
      position: relative;
      background: var(--surface-soft);
      overflow: hidden;
      min-height: 200px;
    }}

    .card-thumb-placeholder {{
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 800;
      color: var(--text-muted);
      font-size: 15px;
    }}

    .card-thumb img {{
      width: 100%;
      height: 100%;
      object-fit: cover;
      display: block;
      transition: transform 0.35s ease;
    }}

    .card:hover .card-thumb img {{
      transform: scale(1.03);
    }}

    .card-body {{
      padding: 22px 26px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      gap: 12px;
    }}

    .card-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px 12px;
      align-items: center;
      font-size: 13px;
      color: var(--text-muted);
    }}

    .badge {{
      padding: 2px 10px;
      border-radius: 999px;
      background: var(--badge-bg);
      color: var(--badge-text);
      font-weight: 700;
      font-size: 12px;
    }}

    .badge-ai {{
      background: var(--badge-ai-bg);
      color: var(--badge-ai-text);
    }}

    .card h3 {{
      margin: 0 0 8px;
      font-size: 1.32rem;
      font-weight: 800;
      line-height: 1.5;
      color: var(--text);
    }}

    .card p {{
      margin: 0;
      color: var(--text-muted);
      font-size: 15px;
      line-height: 1.85;
    }}

    .card-footer {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding-top: 12px;
      border-top: 1px dashed var(--border);
      font-size: 13.5px;
    }}

    .read-more {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      color: var(--accent);
      font-weight: 800;
    }}

    .site-footer {{
      margin-top: 48px;
      padding-top: 20px;
      border-top: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      font-size: 13.5px;
      color: var(--text-muted);
    }}

    .site-footer a {{
      color: var(--accent);
      text-decoration: none;
      font-weight: 700;
    }}

    @media (max-width: 720px) {{
      .topbar-inner {{
        height: 50px;
        padding: 0 14px;
      }}
      .container {{
        padding: 18px 12px 56px;
      }}
      .hero {{
        padding: 22px 18px;
        border-radius: 16px;
      }}
      .card {{
        grid-template-columns: 1fr;
      }}
      .card-thumb {{
        min-height: 185px;
        max-height: 210px;
      }}
      .card-body {{
        padding: 18px 18px;
      }}
      .card h3 {{
        font-size: 1.16rem;
      }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="brand" href="./">
        <span class="brand-dot"></span>
        <span>مقالات فارسی X</span>
      </a>
      <div class="topbar-actions">
        <a class="gh-pill" href="{esc(repo_url)}" target="_blank" rel="noopener" title="حمایت با ستاره در گیت‌هاب">
          <svg class="star-icon" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
          <span>Star در گیت‌هاب</span>
        </a>
        <button class="icon-btn" id="themeToggle" type="button" title="تغییر حالت شب و روز" aria-label="تغییر حالت شب و روز">
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>
        </button>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="hero">
      <div class="hero-text">
        <div class="hero-tag">منتخبی از مقالات خوب X (توییتر)</div>
        <h1>مقالات برگزیده X در توسعه فردی و هوش مصنوعی</h1>
        <p>مجموعه‌ای از بهترین مقاله‌های بلند و وایرال X (توییتر) درباره توسعه فردی، ذهنیت و هوش مصنوعی با ترجمه دقیق و روان فارسی، ساختار خوانا و تصاویر کامل.</p>
      </div>
      <div class="hero-cta">
        <a class="star-cta" href="{esc(repo_url)}" target="_blank" rel="noopener">
          <svg class="star-icon" viewBox="0 0 24 24" width="18" height="18" fill="currentColor"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
          <span>اگر مفید بود در گیت‌هاب Star بدهید</span>
        </a>
      </div>
    </section>

    <div class="filter-bar">
      <div class="filter-pills" role="tablist" aria-label="فیلتر موضوعی مقالات">
        <button class="filter-btn active" type="button" data-filter="all" role="tab" aria-selected="true">
          <span>همه مقالات</span>
          <span class="filter-count">{to_fa_num(total)}</span>
        </button>
        <button class="filter-btn" type="button" data-filter="personal-dev" role="tab" aria-selected="false">
          <span>توسعه فردی</span>
          <span class="filter-count">{to_fa_num(pd_count)}</span>
        </button>
        <button class="filter-btn" type="button" data-filter="ai" role="tab" aria-selected="false">
          <span>هوش مصنوعی</span>
          <span class="filter-count">{to_fa_num(ai_count)}</span>
        </button>
      </div>
      <span class="count-pill" id="visibleCount">{to_fa_num(total)} مقاله</span>
    </div>

    <section class="cards" id="articlesGrid">
{cards_html}
    </section>

    <footer class="site-footer">
      <span>منتخبی از مقالات خوب X (توییتر) به فارسی روان</span>
      <a href="{esc(repo_url)}" target="_blank" rel="noopener">مخزن پروژه در GitHub ←</a>
    </footer>
  </main>

  <script>
    const themeBtn = document.getElementById('themeToggle');
    const savedTheme = localStorage.getItem('articles_fa_theme') || localStorage.getItem('dankoe_article_theme');
    if (savedTheme === 'dark' || (!savedTheme && window.matchMedia('(prefers-color-scheme: dark)').matches)) {{
      document.documentElement.setAttribute('data-theme', 'dark');
    }}
    themeBtn.addEventListener('click', () => {{
      const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
      if (isDark) {{
        document.documentElement.removeAttribute('data-theme');
        localStorage.setItem('articles_fa_theme', 'light');
      }} else {{
        document.documentElement.setAttribute('data-theme', 'dark');
        localStorage.setItem('articles_fa_theme', 'dark');
      }}
    }});

    // Category filter tabs
    const faDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
    const toFa = (n) => String(n).replace(/\\d/g, (d) => faDigits[Number(d)]);
    const filterBtns = document.querySelectorAll('.filter-btn');
    const cards = document.querySelectorAll('#articlesGrid .card');
    const visibleCountEl = document.getElementById('visibleCount');

    function applyFilter(cat) {{
      let shown = 0;
      cards.forEach((card) => {{
        const match = cat === 'all' || card.dataset.category === cat;
        card.classList.toggle('hidden', !match);
        if (match) shown += 1;
      }});
      filterBtns.forEach((btn) => {{
        const active = btn.dataset.filter === cat;
        btn.classList.toggle('active', active);
        btn.setAttribute('aria-selected', active ? 'true' : 'false');
      }});
      visibleCountEl.textContent = toFa(shown) + ' مقاله';
    }}

    filterBtns.forEach((btn) => {{
      btn.addEventListener('click', () => applyFilter(btn.dataset.filter));
    }});

    // Support URL hash like #ai or #personal-dev
    const hashCat = location.hash.replace('#', '');
    if (hashCat === 'ai' || hashCat === 'personal-dev') {{
      applyFilter(hashCat);
    }}
  </script>
</body>
</html>
"""


def render_sitemap(data: dict[str, Any]) -> str:
    base_url = data["site"]["base_url"].rstrip("/")
    articles = data.get("articles", [])
    latest_date = max((a.get("date_iso", "2026-12-07") for a in articles), default="2026-12-07")

    urls = [
        f"""  <url>
    <loc>{base_url}/</loc>
    <lastmod>{latest_date}</lastmod>
    <priority>1.0</priority>
  </url>"""
    ]
    for a in articles:
        urls.append(
            f"""  <url>
    <loc>{base_url}/{esc(a['slug'])}/</loc>
    <lastmod>{esc(a.get('date_iso', latest_date))}</lastmod>
    <priority>0.9</priority>
  </url>"""
        )

    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"


def build_site() -> None:
    data = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    INDEX_PATH.write_text(render_index(data), encoding="utf-8")
    SITEMAP_PATH.write_text(render_sitemap(data), encoding="utf-8")
    print(f"✅ سایت به‌روزرسانی شد: index.html ({len(data.get('articles', []))} مقاله) و sitemap.xml")


if __name__ == "__main__":
    build_site()
