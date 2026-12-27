---
name: daily-article
description: >-
  Daily X-only workflow for discovering viral X (Twitter) Articles in Personal
  Development and AI via the built-in browser, displaying them in an interactive
  inline chat widget, translating them into fluent Persian, publishing to
  articles-fa (https://latifii.github.io/articles-fa/), and generating Persian
  X/Twitter posts. Use whenever the user asks to find today's/new/popular X
  articles ("مقاله‌های امروز رو پیدا کن", "مقاله جدید پیشنهاد بده"), translate
  and publish an article, manage the queue, or write X posts.
---

# Daily X-Only Article Discovery, Translation & Publishing (`articles-fa`)

This repository (`https://latifii.github.io/articles-fa/`) publishes fluent Persian translations of viral long-form **X (Twitter) Articles** across two categories:
1. **Personal Development (`personal-dev`)** — Identity, mindset, habits, career, solo business, deep work, psychology (`warm` amber theme).
2. **Artificial Intelligence (`ai`)** — AI agents, LLMs, coding workflows, prompting, practical guides (`tech` blue theme).

## Architecture

- `data/sources.json`: Curated X accounts (with `Articles` tabs) and X Advanced Search URLs for both categories.
- `data/articles.json`: Published articles registry (used to rebuild site and block duplicates).
- `data/queue.json`: Persistent X discovery queue (`queued`, `in_progress`, `published`, `rejected`).
- `tools/discover.py`: X-only queue manager & bookmark-virality scorer (`--plan`, `--import-json`, `--add`, `--list`, `--reject`).
- `tools/fetch_article.py`: Scaffolds `drafts/<slug>/article.json` and downloads X image URLs (`pbs.twimg.com`) into `<slug>/images/`.
- `tools/publish_article.py`: Generates `<slug>/index.html`, updates `data/articles.json` & `data/queue.json`, creates `drafts/<slug>/x-post.md`, and rebuilds `index.html` + `sitemap.xml`.
- `tools/build_site.py`: Rebuilds root `index.html` (with category filters) and `sitemap.xml`.

---

## Phase 1: X-Only Discovery via Browser Subagent ("مقاله‌های امروز رو پیدا کن")

**IMPORTANT:**
- Discover **exclusively on X (`x.com`)** (no external blogs/RSS/HN unless requested).
- **Strict 30-day recency window (`max_age_days: 30`)**: ONLY collect articles published within the **last 30 days**! Always run `python tools/discover.py --plan --json` first to get the exact dynamic `since:YYYY-MM-DD` search URLs, and instruct the browser subagent to skip any X Article older than 30 days even on creator `Articles` tabs.

1. Read the scan plan:
   ```powershell
   python tools/discover.py --plan --json
   ```
   Also check `data/articles.json` and `data/queue.json` so you tell the browser subagent which URLs/titles are already published or rejected.

2. **Delegate live X scanning to the `browser` subagent** (`Model: "flash"`):
   - Instruct the browser subagent to open X (`https://x.com`), check if logged in (if X shows a login wall, pause immediately and report so the user can sign in once in the browser pane).
   - Scan **both** categories (unless user asked for only one):
     - Visit the `Articles` tab of priority creators (e.g., `https://x.com/thedankoe/articles`, `https://x.com/SahilBloom/articles`, `https://x.com/george__mack/articles`, `https://x.com/karpathy/articles`, `https://x.com/0xMovez/articles`, `https://x.com/emollick/articles`, `https://x.com/bcherny/articles`, `https://x.com/swyx/articles`) AND/OR run the X Top Search URLs from `data/sources.json` (looking specifically for long-form **X Articles** or viral long posts with high Likes/Bookmarks/Views).
   - Collect for each candidate (aim for 4–5 Personal Dev + 4–5 AI):
     - Exact `url` (`https://x.com/.../status/...` or `https://x.com/.../article/...`)
     - Exact `title` (headline of the X Article or opening hook)
     - `author` & `author_handle`
     - Live `likes`, `bookmarks`, `views`, `reposts`
     - `published_at` (date shown on X)
     - 1–2 sentence raw snippet so we can write a crisp Persian summary (`title_fa` & `summary_fa`).

3. **Ingest & Score into `data/queue.json`**:
   Write the discovered JSON array to `drafts/latest_scan.json` and import:
   ```powershell
   python tools/discover.py --import-json drafts/latest_scan.json
   python tools/discover.py --list --limit 10 --json
   ```

4. **Display as an Interactive Inline Chat Widget (`generative_ui`)**:
   - Read `C:\Users\Hamed\.gemini\antigravity\builtin\skills\generative_ui\SKILL.md` before generating the widget.
   - Create an HTML artifact in the conversation artifact directory (e.g. `x-articles-picks.html`) using `write_file` with `ArtifactMetadata` (`UserFacing: true`, `RequestFeedback: false`), Tailwind (`https://www.gstatic.com/antigravity/web/dev/tailwindcss.min.js`), RTL Persian (`dir="rtl"`), and Antigravity theme tokens (`--card`, `--foreground`, `--muted-foreground`, `--primary`, `--card-border`).
   - Include:
     - Compact filter tabs (`همه`, `توسعه فردی`, `هوش مصنوعی`) showing counts — default to `توسعه فردی` or a clean compact view so the inline embed stays sleek and readable without clipping!
     - Each card shows: Number (`#1`), Viral Score badge (`94/100`), Persian title + English original title, 1-line Persian summary, Author `@handle`, live stats (`🔖 Bookmarks`, `❤️ Likes`, `👁️ Views`), a direct **"مشاهده در X ↗"** link, and a **"کپی دستور ترجمه"** button that copies `"مقاله شماره X (ID) رو ترجمه و منتشر کن"`.
   - Embed inline in chat with `<agent-embed src="file:///.../x-articles-picks.html"></agent-embed>`.
   - Underneath the widget, briefly ask which number/ID to translate today (or which ones to reject).

---

## Phase 2: Extract Full X Article & Images

Once the user picks an article:
1. Delegate opening the exact X Article URL to the `browser` subagent (reusing the active browser subagent via `send_message` if one is open on X!) to scroll through the entire X Article and extract:
   - Full unedited article text (every heading, paragraph, list, quote, code block, and link)
   - All inline image URLs (`pbs.twimg.com/media/...`) in order
   - Exact author name, handle, and publish date.
2. Save the extracted text to `drafts/<slug>/source.md`.
3. Download images & scaffold `drafts/<slug>/article.json`:
   ```powershell
   python tools/fetch_article.py <QUEUE_ID_OR_URL> --slug <clean-english-slug> --images <img_url_1> <img_url_2> ...
   ```

---

## Phase 3: High-Quality Persian Translation

**MANDATORY:** Always read and follow the dedicated `.agents/skills/persian-article-translator/SKILL.md` skill before writing the translation!
Execute all 5 editorial stages from that skill (Pre-Translation Analysis & Glossary -> Full Faithful Translation -> Native Persian Anti-Translationese Polish -> Rich HTML Structuring -> Final Fidelity Audit) when populating `drafts/<slug>/article.json`.
- **Theme**: `"warm"` for `personal-dev`, `"tech"` for `ai`.

---

## Phase 4: Publish & Generate Viral Persian X Posts

Fill `x_posts` in `drafts/<slug>/article.json` with 3 ready-to-post formats (using `{{URL}}`):
1. **`single_tweet`**: Bookmark-magnet hook + 3–4 bullet takeaways + link + bookmark CTA.
2. **`thread`**: 3–5 concise tweets ending with link & CTA.
3. **`quote_tweet`**: One memorable translated quote + author + link.

Publish in one command:
```powershell
python tools/publish_article.py drafts/<slug>/article.json
```

Present the generated X posts directly in chat and ask if the user wants to `git add`, `git commit`, and `git push` to deploy live on GitHub Pages.
