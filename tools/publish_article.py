#!/usr/bin/env python3
"""
Publish a translated article from drafts/<slug>/article.json:
1. Generates <slug>/index.html with unified warm (personal-dev) or tech (ai) theme,
   full SEO/OG meta tags, GA4, TOC, reading progress bar, share menu, dark mode,
   copy buttons for code blocks, and print/PDF styling.
2. Upserts metadata into data/articles.json (newest first).
3. Marks matching entry as 'published' in data/queue.json.
4. Writes ready-to-post Persian Twitter/X drafts into drafts/<slug>/x-post.md.
5. Rebuilds root index.html and sitemap.xml via build_site.py.
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ARTICLES_PATH = DATA_DIR / "articles.json"
QUEUE_PATH = DATA_DIR / "queue.json"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site  # noqa: E402
import discover  # noqa: E402


def esc(val: str) -> str:
    return html.escape(val or "", quote=True)


THEMES = {
    "warm": {
        "fonts": "https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&display=swap",
        "light_vars": """      --bg: #f8f7f4;
      --surface: #ffffff;
      --surface-soft: #f3f1ec;
      --text: #1c1e26;
      --text-muted: #58606e;
      --border: #e3dfd6;
      --accent: #b45309;
      --accent-soft: #fef3c7;
      --quote-bg: #faf8f3;
      --code-bg: #181a20;
      --code-text: #eef2f7;
      --badge-bg: #f5efe6;
      --badge-text: #92400e;
      --shadow: 0 10px 34px rgba(24, 24, 27, 0.06);""",
        "dark_vars": """      --bg: #0f1116;
      --surface: #171a22;
      --surface-soft: #1f232e;
      --text: #e8eaef;
      --text-muted: #9ca3b3;
      --border: #2c3240;
      --accent: #f59e0b;
      --accent-soft: #2a2114;
      --quote-bg: #1c202a;
      --code-bg: #0a0c10;
      --code-text: #eef2f7;
      --badge-bg: #292218;
      --badge-text: #fbbf24;
      --shadow: 0 12px 38px rgba(0, 0, 0, 0.45);""",
        "print_link": "#92400e",
    },
    "tech": {
        "fonts": "https://fonts.googleapis.com/css2?family=Vazirmatn:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap",
        "light_vars": """      --bg: #f8f9fb;
      --surface: #ffffff;
      --surface-soft: #f1f4f9;
      --text: #1b2230;
      --text-muted: #556070;
      --border: #dfe5ef;
      --accent: #1a66ff;
      --accent-soft: #eaf1ff;
      --quote-bg: #f5f7fc;
      --code-bg: #111622;
      --code-text: #e6edf7;
      --badge-bg: #eef2ff;
      --badge-text: #254edb;
      --shadow: 0 8px 30px rgba(15, 23, 42, 0.06);""",
        "dark_vars": """      --bg: #0d1117;
      --surface: #151b24;
      --surface-soft: #1c2430;
      --text: #e6edf3;
      --text-muted: #9aa6b8;
      --border: #2a3444;
      --accent: #5b9bff;
      --accent-soft: #16253f;
      --quote-bg: #19212d;
      --code-bg: #0a0e14;
      --code-text: #e6edf7;
      --badge-bg: #1c2a46;
      --badge-text: #8bb8ff;
      --shadow: 0 10px 35px rgba(0, 0, 0, 0.4);""",
        "print_link": "#1a66ff",
    },
}


def render_article_html(art: dict[str, Any], site: dict[str, Any]) -> str:
    theme_key = art.get("theme") or ("tech" if art.get("category") == "ai" else "warm")
    theme = THEMES.get(theme_key, THEMES["warm"])

    base_url = site["base_url"].rstrip("/")
    repo_url = site["repo_url"]
    ga_id = site["ga_id"]

    slug = art["slug"]
    page_url = f"{base_url}/{slug}/"
    title = art["title"]
    orig_title = art.get("original_title", "")
    summary = art.get("summary", "")
    author = art.get("author", "")
    handle = art.get("author_handle", "")
    badge = art.get("badge") or ("هوش مصنوعی و ایجنت‌ها" if art.get("category") == "ai" else "توسعه فردی و ذهنیت")
    read_time = art.get("read_time", "")
    date_fa = art.get("date_fa", "")
    source_url = art.get("source_url", "")
    source_label = art.get("source_label") or ("مطالعه نسخه اصلی در X" if "x.com" in source_url else "مطالعه نسخه اصلی")

    cover_rel = (art.get("cover_image") or "").lstrip("./")
    og_image = f"{base_url}/{cover_rel}" if cover_rel else f"{base_url}/fix-your-life-in-1-day/images/img_01.jpg"

    toc_items = art.get("toc") or []
    toc_html = ""
    if toc_items:
        li_lines = "\n".join(
            f'          <li><a href="#{esc(t["id"])}">{esc(t["title"])}</a></li>'
            for t in toc_items
            if t.get("id") and t.get("title")
        )
        toc_html = f"""      <nav class="toc" id="toc" aria-label="فهرست مطالب">
        <div class="toc-title">فهرست مطالب</div>
        <ul class="toc-list">
{li_lines}
        </ul>
      </nav>"""

    handle_html = ""
    if handle:
        clean_h = handle.lstrip("@")
        handle_html = f' (<a href="https://x.com/{esc(clean_h)}" target="_blank" rel="noopener" class="ltr">@{esc(clean_h)}</a>)'

    source_btn_top = (
        f'          <a class="action-pill" href="{esc(source_url)}" target="_blank" rel="noopener">نسخه اصلی ↗</a>'
        if source_url
        else ""
    )
    source_btn_footer = (
        f'          <a class="btn" href="{esc(source_url)}" target="_blank" rel="noopener">{esc(source_label)}</a>'
        if source_url
        else ""
    )

    share_title_js = json.dumps(f"{title} — ترجمه فارسی", ensure_ascii=False)
    body_html = art.get("body_html", "").strip()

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
  <title>{esc(title)} | ترجمه فارسی</title>
  <meta name="description" content="{esc(summary)}" />
  <link rel="canonical" href="{esc(page_url)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{esc(title)} | ترجمه فارسی" />
  <meta property="og:description" content="{esc(summary)}" />
  <meta property="og:url" content="{esc(page_url)}" />
  <meta property="og:image" content="{esc(og_image)}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{esc(title)} | ترجمه فارسی" />
  <meta name="twitter:description" content="{esc(summary)}" />
  <meta name="twitter:image" content="{esc(og_image)}" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="{theme['fonts']}" rel="stylesheet" />
  <style>
    :root {{
{theme['light_vars']}
    }}

    [data-theme="dark"] {{
{theme['dark_vars']}
    }}

    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}

    body {{
      margin: 0;
      padding: 0;
      background: var(--bg);
      color: var(--text);
      font-family: "Vazirmatn", Tahoma, "Segoe UI", sans-serif;
      font-size: 17.5px;
      line-height: 2.02;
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

    .read-progress {{
      position: absolute;
      bottom: -1px;
      right: 0;
      height: 2.5px;
      width: 0%;
      background: var(--accent);
      transition: width 0.08s linear;
    }}

    .topbar-inner {{
      max-width: 860px;
      height: 54px;
      margin: 0 auto;
      padding: 0 20px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}

    .back-link {{
      display: inline-flex;
      align-items: center;
      gap: 7px;
      font-size: 14px;
      font-weight: 700;
      color: var(--text-muted);
      text-decoration: none;
      padding: 6px 10px;
      margin-right: -10px;
      border-radius: 10px;
      transition: background 0.15s ease, color 0.15s ease;
    }}

    .back-link:hover {{
      background: var(--surface-soft);
      color: var(--text);
      text-decoration: none;
    }}

    .topbar-actions {{
      display: flex;
      align-items: center;
      gap: 6px;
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
      text-decoration: none;
      transition: background 0.15s ease, color 0.15s ease, border-color 0.15s ease, transform 0.12s ease;
    }}

    .icon-btn:hover {{
      background: var(--surface-soft);
      border-color: var(--border);
      color: var(--accent);
      text-decoration: none;
    }}

    .icon-btn:active {{ transform: scale(0.94); }}
    .icon-btn svg {{ width: 19px; height: 19px; display: block; }}
    .icon-btn .icon-moon {{ display: block; }}
    .icon-btn .icon-sun {{ display: none; }}
    [data-theme="dark"] .icon-btn .icon-moon {{ display: none; }}
    [data-theme="dark"] .icon-btn .icon-sun {{ display: block; }}

    .article-toolbar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 12px 0;
      margin: -10px 0 24px;
      border-bottom: 1px solid var(--border);
    }}

    .toolbar-group {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 8px;
    }}

    .action-pill {{
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--text);
      cursor: pointer;
      text-decoration: none;
      transition: all 0.15s ease;
    }}

    .action-pill:hover {{
      border-color: var(--accent);
      color: var(--accent);
      background: var(--surface);
      text-decoration: none;
    }}

    .action-pill svg {{ width: 15px; height: 15px; flex-shrink: 0; }}

    .share-menu-wrap {{
      position: relative;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }}

    .share-popover {{
      display: none;
      position: absolute;
      top: calc(100% + 8px);
      right: 0;
      z-index: 50;
      min-width: 190px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 6px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.14);
    }}

    .share-popover.open {{
      display: flex;
      flex-direction: column;
      gap: 2px;
    }}

    .share-item {{
      font-family: inherit;
      font-size: 13.5px;
      font-weight: 600;
      display: flex;
      align-items: center;
      gap: 9px;
      width: 100%;
      padding: 8px 11px;
      border: none;
      border-radius: 9px;
      background: transparent;
      color: var(--text);
      text-decoration: none;
      cursor: pointer;
      text-align: right;
      transition: background 0.12s ease, color 0.12s ease;
    }}

    .share-item:hover {{
      background: var(--surface-soft);
      color: var(--accent);
      text-decoration: none;
    }}

    .share-item svg {{ width: 16px; height: 16px; flex-shrink: 0; }}

    .toast {{
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%) translateY(20px);
      background: var(--text);
      color: var(--surface);
      padding: 9px 18px;
      border-radius: 999px;
      font-size: 13.5px;
      font-weight: 600;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
      z-index: 200;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
    }}

    .toast.show {{ opacity: 1; transform: translateX(-50%) translateY(0); }}

    .btn {{
      font-family: inherit;
      font-size: 13px;
      font-weight: 600;
      padding: 6px 13px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      cursor: pointer;
      text-decoration: none;
      transition: all 0.15s ease;
    }}

    .btn:hover {{ border-color: var(--accent); color: var(--accent); }}

    .container {{
      max-width: 860px;
      margin: 24px auto 72px;
      padding: 0 18px;
    }}

    article {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 20px;
      padding: 40px 44px;
      box-shadow: var(--shadow);
    }}

    .meta-badges {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 16px;
    }}

    .badge {{
      font-size: 12.5px;
      font-weight: 600;
      padding: 4px 12px;
      border-radius: 999px;
      background: var(--badge-bg);
      color: var(--badge-text);
    }}

    h1 {{
      font-size: clamp(1.75rem, 3.4vw, 2.35rem);
      line-height: 1.45;
      font-weight: 800;
      margin: 0 0 14px;
      color: var(--text);
    }}

    .author-bar {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px 20px;
      color: var(--text-muted);
      font-size: 14.5px;
      margin-bottom: 24px;
      padding-bottom: 18px;
      border-bottom: 1px solid var(--border);
    }}

    a {{ color: var(--accent); text-decoration: none; font-weight: 600; }}
    a:hover {{ text-decoration: underline; }}

    h2 {{
      font-size: 1.44rem;
      font-weight: 800;
      margin: 48px 0 18px;
      padding-top: 24px;
      border-top: 1px solid var(--border);
      color: var(--text);
      scroll-margin-top: 76px;
      line-height: 1.55;
    }}

    h3 {{
      font-size: 1.18rem;
      font-weight: 800;
      margin: 30px 0 12px;
      color: var(--accent);
      scroll-margin-top: 76px;
    }}

    p {{ margin: 0 0 17px; }}
    ul, ol {{ margin: 0 0 20px; padding-right: 26px; padding-left: 0; }}
    li {{ margin-bottom: 10px; }}
    strong {{ font-weight: 700; color: var(--text); }}

    blockquote {{
      margin: 24px 0;
      padding: 18px 22px;
      background: var(--quote-bg);
      border: 1px solid var(--border);
      border-right: 4px solid var(--accent);
      border-radius: 12px;
      color: var(--text);
    }}

    blockquote p:last-child {{ margin-bottom: 0; }}

    .toc {{
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px 24px;
      margin: 26px 0 34px;
    }}

    .toc-title {{
      font-weight: 800;
      font-size: 16px;
      margin-bottom: 12px;
      color: var(--text);
    }}

    .toc-list {{
      list-style: none;
      padding: 0;
      margin: 0;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
      gap: 6px 18px;
      font-size: 14.5px;
    }}

    .toc-list a {{ display: block; padding: 4px 0; color: var(--text-muted); font-weight: 500; }}
    .toc-list a:hover {{ color: var(--accent); }}

    figure {{
      margin: 26px 0;
      padding: 12px;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 14px;
      text-align: center;
    }}

    figure img {{
      max-width: 100%;
      height: auto;
      border-radius: 10px;
      display: block;
      margin: 0 auto;
    }}

    figcaption {{ margin-top: 10px; font-size: 13.5px; color: var(--text-muted); }}

    .callout {{
      background: var(--accent-soft);
      border: 1px solid color-mix(in srgb, var(--accent) 30%, var(--border));
      border-radius: 14px;
      padding: 16px 20px;
      margin: 24px 0;
      font-size: 15.5px;
    }}

    .protocol-box, .prompt-card {{
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 22px 24px;
      margin: 24px 0;
    }}

    .protocol-box h3, .prompt-title {{ margin-top: 0; font-weight: 800; color: var(--accent); }}

    .game-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 12px;
      margin: 22px 0;
    }}

    .game-card {{
      background: var(--surface-soft);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 14px 16px;
    }}

    .game-card-title {{ font-weight: 800; color: var(--accent); margin-bottom: 4px; font-size: 15.5px; }}
    .game-card p {{ margin: 0; font-size: 14.5px; line-height: 1.8; }}

    code.inline {{
      font-family: "JetBrains Mono", Consolas, monospace;
      font-size: 0.86em;
      direction: ltr;
      unicode-bidi: isolate;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      padding: 1px 6px;
      border-radius: 6px;
      color: var(--accent);
    }}

    .code-wrap {{
      position: relative;
      margin: 16px 0 22px;
      border-radius: 12px;
      overflow: hidden;
      border: 1px solid #263042;
      background: var(--code-bg);
      direction: ltr;
      text-align: left;
    }}

    .code-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 8px 14px;
      background: #1a2232;
      color: #9cb0cc;
      font-family: "JetBrains Mono", Consolas, monospace;
      font-size: 12px;
      border-bottom: 1px solid #263042;
    }}

    .copy-btn {{
      font-family: "Vazirmatn", sans-serif;
      font-size: 12px;
      padding: 3px 10px;
      border-radius: 6px;
      border: 1px solid #38465e;
      background: #232e42;
      color: #e6edf7;
      cursor: pointer;
    }}

    .copy-btn:hover {{ background: #2f3e58; }}

    pre {{
      margin: 0;
      padding: 14px 16px;
      overflow-x: auto;
      font-family: "JetBrains Mono", Consolas, monospace;
      font-size: 13.3px;
      line-height: 1.65;
      color: var(--code-text);
      white-space: pre;
    }}

    .author-footer {{
      margin-top: 40px;
      padding: 20px 22px;
      border-radius: 14px;
      background: var(--surface-soft);
      border: 1px solid var(--border);
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 12px;
    }}

    .ltr {{
      direction: ltr;
      unicode-bidi: isolate;
      display: inline-block;
    }}

    @media (max-width: 680px) {{
      .topbar-inner {{ height: 50px; padding: 0 14px; }}
      .container {{ margin: 14px auto 48px; padding: 0 10px; }}
      article {{ padding: 20px 16px; border-radius: 14px; }}
      body {{ font-size: 15.8px; line-height: 1.9; }}
      h1 {{ font-size: 1.5rem; }}
      h2 {{ font-size: 1.24rem; margin: 34px 0 14px; padding-top: 18px; scroll-margin-top: 62px; }}
      h3 {{ font-size: 1.08rem; scroll-margin-top: 62px; }}
      .toc, .protocol-box, .prompt-card {{ padding: 16px 14px; }}
      blockquote {{ padding: 14px 16px; margin: 18px 0; }}
      figure {{ padding: 8px; margin: 18px 0; }}
    }}

    @page {{ size: A4; margin: 18mm 16mm; }}

    @media print {{
      .topbar, .article-toolbar, .toast, .copy-btn {{ display: none !important; }}
      body {{ background: #ffffff !important; color: #111111 !important; font-size: 11.5pt; line-height: 1.85; }}
      .container {{ max-width: 100%; margin: 0; padding: 0; }}
      article {{ border: none; box-shadow: none; padding: 0; background: #ffffff !important; }}
      h1, h2, h3 {{ break-after: avoid; page-break-after: avoid; }}
      figure, blockquote, .callout, .game-card, .author-footer {{ break-inside: avoid; page-break-inside: avoid; }}
      a {{ color: {theme['print_link']} !important; text-decoration: none; }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <a class="back-link" href="../" aria-label="بازگشت به همه مقالات">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>
        <span>همه مقالات</span>
      </a>
      <div class="topbar-actions">
        <a class="icon-btn" href="{esc(repo_url)}" target="_blank" rel="noopener" title="حمایت با ستاره در گیت‌هاب" aria-label="ستاره در گیت‌هاب">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"/></svg>
        </a>
        <a class="icon-btn" href="#toc" title="فهرست مطالب" aria-label="فهرست مطالب">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><line x1="3" y1="6" x2="3.01" y2="6"/><line x1="3" y1="12" x2="3.01" y2="12"/><line x1="3" y1="18" x2="3.01" y2="18"/></svg>
        </a>
        <button class="icon-btn" id="themeToggle" type="button" title="تغییر حالت شب و روز" aria-label="تغییر حالت شب و روز">
          <svg class="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
          <svg class="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>
        </button>
      </div>
    </div>
    <div class="read-progress" id="readProgress"></div>
  </header>

  <main class="container">
    <article>
      <div class="meta-badges">
        <span class="badge">{esc(badge)}</span>
        <span class="badge">{esc(read_time)}</span>
      </div>

      <h1>{esc(title)}</h1>

      <div class="author-bar">
        <span>نویسنده: <strong>{esc(author)}</strong>{handle_html}</span>
        <span>تاریخ: {esc(date_fa)}</span>
      </div>

      <div class="article-toolbar">
        <div class="toolbar-group">
          <div class="share-menu-wrap">
            <button class="action-pill" id="shareBtn" type="button">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>
              <span>اشتراک‌گذاری</span>
            </button>
            <div class="share-popover" id="sharePopover">
              <a class="share-item" id="shareX" target="_blank" rel="noopener">اشتراک در X (توییتر)</a>
              <a class="share-item" id="shareTelegram" target="_blank" rel="noopener">ارسال در تلگرام</a>
              <a class="share-item" id="shareWhatsApp" target="_blank" rel="noopener">ارسال در واتساپ</a>
              <button class="share-item" id="copyLinkBtn" type="button">کپی لینک مقاله</button>
            </div>
          </div>
          <button class="action-pill" type="button" onclick="window.print()">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 6 2 18 2 18 9"/><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/></svg>
            <span>چاپ / PDF</span>
          </button>
        </div>
        <div class="toolbar-group">
{source_btn_top}
        </div>
      </div>

{toc_html}

{body_html}

      <div class="author-footer">
        <div>
          <strong>{esc(author)}</strong>{handle_html}<br/>
          <span style="font-size:14px; color:var(--text-muted);">ترجمه کامل مقاله «{esc(orig_title)}»</span>
        </div>
        <div style="display:flex; flex-wrap:wrap; gap:8px;">
          <a class="action-pill" href="{esc(repo_url)}" target="_blank" rel="noopener">
            <svg viewBox="0 0 24 24" fill="currentColor" style="color: #eab308;"><path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/></svg>
            <span>Star در گیت‌هاب</span>
          </a>
{source_btn_footer}
        </div>
      </div>
    </article>
  </main>

  <div class="toast" id="toast">لینک مقاله کپی شد ✓</div>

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

    const progressEl = document.getElementById('readProgress');
    window.addEventListener('scroll', () => {{
      const docHeight = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docHeight > 0 ? Math.min(100, Math.max(0, (window.scrollY / docHeight) * 100)) : 0;
      progressEl.style.width = pct + '%';
    }}, {{ passive: true }});

    const pageUrl = window.location.href.split('#')[0];
    const pageTitle = {share_title_js};
    document.getElementById('shareX').href = `https://twitter.com/intent/tweet?text=${{encodeURIComponent(pageTitle)}}&url=${{encodeURIComponent(pageUrl)}}`;
    document.getElementById('shareTelegram').href = `https://t.me/share/url?url=${{encodeURIComponent(pageUrl)}}&text=${{encodeURIComponent(pageTitle)}}`;
    document.getElementById('shareWhatsApp').href = `https://wa.me/?text=${{encodeURIComponent(pageTitle + '\\n' + pageUrl)}}`;

    const shareBtn = document.getElementById('shareBtn');
    const sharePopover = document.getElementById('sharePopover');
    const toast = document.getElementById('toast');

    function showToast(msg) {{
      toast.textContent = msg;
      toast.classList.add('show');
      setTimeout(() => toast.classList.remove('show'), 2200);
    }}

    shareBtn.addEventListener('click', (e) => {{
      e.stopPropagation();
      sharePopover.classList.toggle('open');
    }});

    document.addEventListener('click', (e) => {{
      if (!e.target.closest('.share-menu-wrap')) sharePopover.classList.remove('open');
    }});

    document.getElementById('copyLinkBtn').addEventListener('click', async () => {{
      try {{
        await navigator.clipboard.writeText(pageUrl);
        showToast('لینک مقاله کپی شد ✓');
      }} catch {{
        showToast('امکان کپی خودکار نبود');
      }}
      sharePopover.classList.remove('open');
    }});

    document.querySelectorAll('.copy-btn').forEach((btn) => {{
      btn.addEventListener('click', async () => {{
        const pre = btn.closest('.code-wrap')?.querySelector('pre');
        if (!pre) return;
        try {{
          await navigator.clipboard.writeText(pre.textContent);
          const old = btn.textContent;
          btn.textContent = 'کپی شد ✓';
          setTimeout(() => (btn.textContent = old), 1600);
        }} catch {{}}
      }});
    }});
  </script>
</body>
</html>
"""


def write_x_posts(art: dict[str, Any], site: dict[str, Any], draft_dir: Path) -> Path | None:
    x_posts = art.get("x_posts")
    if not x_posts:
        return None
    live_url = f"{site['base_url'].rstrip('/')}/{art['slug']}/"
    lines = [
        f"# پیش‌نویس‌های انتشار در X (توییتر) — {art['title']}",
        "",
        f"لینک مقاله: {live_url}",
        "",
        "## ۱. توییت تکی (بوکمارک‌خور)",
        "",
        x_posts.get("single_tweet", "").replace("{{URL}}", live_url),
        "",
        "## ۲. رشته‌توییت کوتاه (Thread)",
        "",
    ]
    for i, tw in enumerate(x_posts.get("thread") or [], 1):
        lines.append(f"### توییت {i}")
        lines.append(tw.replace("{{URL}}", live_url))
        lines.append("")
    if x_posts.get("quote_tweet"):
        lines.extend(
            [
                "## ۳. توییت کوتاه نقل‌قولی",
                "",
                x_posts["quote_tweet"].replace("{{URL}}", live_url),
                "",
            ]
        )
    out = draft_dir / "x-post.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def publish(article_json_path: Path) -> int:
    art = json.loads(article_json_path.read_text(encoding="utf-8"))
    articles_data = json.loads(ARTICLES_PATH.read_text(encoding="utf-8"))
    site = articles_data["site"]

    slug = art["slug"]
    out_dir = ROOT / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    out_html = out_dir / "index.html"
    out_html.write_text(render_article_html(art, site), encoding="utf-8")

    # Upsert into data/articles.json (keep newest at the top)
    record = {
        "slug": slug,
        "title": art["title"],
        "original_title": art.get("original_title", ""),
        "category": art.get("category", "personal-dev"),
        "badge": art.get("badge", "توسعه فردی و ذهنیت"),
        "author": art.get("author", ""),
        "author_handle": art.get("author_handle", ""),
        "source_url": art.get("source_url", ""),
        "read_time": art.get("read_time", ""),
        "date_fa": art.get("date_fa", ""),
        "date_iso": art.get("date_iso") or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "summary": art.get("summary", ""),
        "image_count": int(art.get("image_count") or 0),
        "cover_image": art.get("cover_image", ""),
        "theme": art.get("theme") or ("tech" if art.get("category") == "ai" else "warm"),
    }

    existing_list = [a for a in articles_data.get("articles", []) if a["slug"] != slug]
    articles_data["articles"] = [record] + existing_list
    ARTICLES_PATH.write_text(json.dumps(articles_data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Mark published in queue.json
    if QUEUE_PATH.exists():
        qdata = json.loads(QUEUE_PATH.read_text(encoding="utf-8"))
        q_id = art.get("queue_id", "")
        norm_url = discover.normalize_url(art.get("source_url", ""))
        norm_title = discover.normalize_title(art.get("original_title", ""))
        for item in qdata.get("items", []):
            if (
                (q_id and item.get("id") == q_id)
                or (norm_url and discover.normalize_url(item.get("url", "")) == norm_url)
                or (norm_title and discover.normalize_title(item.get("title", "")) == norm_title)
            ):
                item["status"] = "published"
        qdata["updated_at"] = datetime.now(timezone.utc).isoformat()
        QUEUE_PATH.write_text(json.dumps(qdata, ensure_ascii=False, indent=2), encoding="utf-8")

    x_post_path = write_x_posts(art, site, article_json_path.parent)
    build_site.build_site()

    print(f"✅ مقاله منتشر شد: {slug}/index.html")
    print(f"   لینک نهایی پس از Push: {site['base_url'].rstrip('/')}/{slug}/")
    if x_post_path:
        print(f"   پیش‌نویس توییت‌ها: {x_post_path.resolve().relative_to(ROOT)}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Render & publish a translated article from article.json")
    p.add_argument("article_json", help="Path to drafts/<slug>/article.json")
    args = p.parse_args()
    path = Path(args.article_json)
    if not path.exists():
        print(f"❌ فایل پیدا نشد: {path}", file=sys.stderr)
        return 1
    return publish(path)


if __name__ == "__main__":
    raise SystemExit(main())
