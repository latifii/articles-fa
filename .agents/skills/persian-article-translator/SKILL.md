---
name: persian-article-translator
description: >-
  Editorial-grade English-to-Persian translation workflow for long-form X
  (Twitter) articles in Personal Development and Artificial Intelligence.
  Enforces a multi-pass process: structural & tone analysis, complete faithful
  translation, native Persian editorial polish (anti-translationese, ZWNJ,
  rhythm), rich HTML formatting for articles-fa, and a final fidelity audit.
  Use whenever translating any article into Persian for this repository.
---

# Professional Persian Article Translation Workflow

This skill defines the exact editorial standard for translating viral English X Articles into publication-grade, natural, bookmark-worthy Persian for `articles-fa`.

---

## Core Principle

A great Persian translation should read **as if the author originally wrote it in sharp, modern Persian** — without losing a single idea, nuance, structural beat, example, or punchline from the original English.

Never summarize, skip paragraphs, or soften the author's thinking unless explicitly requested.

---

## Stage 1: Pre-Translation Editorial Analysis

Before translating sentence 1, read the entire source (`drafts/<slug>/source.md`) and determine:

1. **Voice & Register**:
   - **Personal Development essays** (e.g., Dan Koe, Pascio, Sahil Bloom): Direct, conversational-yet-sharp, rhythmic, slightly provocative, second-person (`شما`), punchy one-line paragraphs preserved!
   - **AI / Technical guides** (e.g., Karpathy, Movez, Boris Cherny, Trackmind): Crisp, authoritative, engineer-to-engineer clarity. Keep technical precision intact.
2. **Title & Headline Strategy**:
   - Headlines must be **scroll-stopping and bookmark-worthy** in Persian, not literal word-for-word calques.
   - Handle strong English colloquialisms tastefully and naturally (e.g., *"How to unfuck your life in 2027"* → *"چگونه زندگی‌تان را در ۲۰۲۷ از آشفتگی نجات دهید و از نو بسازید"* or *"چگونه در ۲۰۲۷ زندگی‌تان را زیر و رو کنید"* — retaining the raw energy without sounding crude or awkward in Persian).
3. **Glossary / Terminology Lock**:
   - Decide consistent Persian equivalents for recurring concepts **before** starting so the same term is never translated three different ways across sections.
   - Examples:
     - `Flow` → `حالت جریان (<span class="ltr">Flow</span>)` on first mention, then `حالت جریان`
     - `High agency` → `عاملیت بالا (<span class="ltr">High Agency</span>)`
     - `Leverage` → `اهرم`
     - `Compound` / `Compounding` → `اثر مرکب` / `انباشته‌شدن`
     - `Prompt` → `پرامپت` (never awkward literal words)
     - `Agent` → `ایجنت`
     - `Workflow` → `ورک‌فلو` یا `جریان کاری`
     - `Session` → `نشست` یا `<span class="ltr">Session</span>` (stay consistent with repo preference; e.g., `workers` and `session` stay natural for tech readers)
     - `Default` → `پیش‌فرض`

---

## Stage 2: Full Faithful Translation (Pass 1)

Translate **100% of the article** from first line to sign-off:
- Preserve every heading (`h2`, `h3`), numbered step, bullet list, quote, callout, exercise/protocol, and external link.
- Keep the **pacing and paragraph rhythm** of the original: if the author uses short 1-sentence punchlines for dramatic contrast, keep them short in Persian — do not merge 5 punchy lines into one heavy wall of text.
- Preserve all inline links (`<a href="..." target="_blank" rel="noopener">...</a>`) and place every downloaded image (`<figure><img src="images/img_XX.jpg" alt="توضیح دقیق فارسی" /></figure>`) in its exact original position in the flow.

---

## Stage 3: Native Persian Editorial Polish (Pass 2 — Anti-Translationese)

Re-read every translated paragraph as a Persian editor and eliminate all "ترجمه‌زدگی" (stiff translationese):

### 1. Anti-Translationese Blacklist (NEVER write these)
- ❌ `مورد استفاده قرار می‌گیرد` → ✅ `استفاده می‌شود` / `به کار می‌رود`
- ❌ `توسط شما انجام می‌شود` (passive overuse) → ✅ Active voice: `شما انجام می‌دهید`
- ❌ `این چیزی است که...` (literal "This is what...") → ✅ `دقیقاً همین است که...` / `ماجرا اینجاست که...`
- ❌ `در پایان روز` (literal "At the end of the day") → ✅ `در نهایت` / `ته‌ته‌اش` / `آخر سر`
- ❌ `بگذارید صادق باشم` (overused) → ✅ `راستش را بخواهید` / `روراست بگویم`
- ❌ `شما نمی‌توانید...` repeated 10 times → ✅ Vary naturally: `نمی‌شود...`، `امکان ندارد...`، `نمی‌توانید...`
- ❌ `یک نفر` / `یک چیز` (excessive `یک` from English "a/an") → ✅ Drop unnecessary `یک` (`تصمیم درست` instead of `یک تصمیم درست`)
- ❌ `این به شما کمک می‌کند تا...` → ✅ `کمکتان می‌کند...` / `باعث می‌شود...`

### 2. Persian Orthography & Typography Standards
- **Strict ZWNJ (نیم‌فاصله `‌`)**:
  - Prefixes/suffixes: `می‌شود`, `می‌کند`, `نمی‌توانید`, `به‌عنوان`, `به‌جای`, `به‌سرعت`, `زندگی‌تان`, `ذهن‌تان`, `کارهای‌تان` (یا `کارهایتان`), `این‌طور`, `همان‌طور`, `کسب‌وکار`, `دست‌وپنجه`, `گام‌به‌گام`.
  - Plural `ها`: `عادت‌ها`, `هدف‌ها`, `مدل‌ها`, `ایجنت‌ها`.
- **Punctuation**:
  - Use Persian comma `،` and question mark `؟` in Persian prose.
  - Use `«...»` for Persian quotes and emphasis titles; use em-dash `—` cleanly for parenthetical pauses.
  - Use Persian digits (`۰۱۲۳۴۵۶۷۸۹`) inside Persian prose (`۱ ساعت`, `۷ قدم`, `۲۰۲۷`), while keeping Latin digits inside code blocks, URLs, handles, and model names (`GPT-6.3`, `Gemini 4`).
- **BiDi / LTR Wrapping**:
  - Wrap English words, proper names, frameworks, handles, and shortcuts inside `<span class="ltr">...</span>` so RTL browsers never scramble punctuation (e.g., `حالت جریان (<span class="ltr">Flow</span>)` or `<span class="ltr">@IAmPascio</span>`).
  - Wrap inline technical commands/files in `<code class="inline">...</code>`.

---

## Stage 4: Visual & Structural Elevation (HTML Formatting)

Turn the polished text into a scannable, enjoyable reading experience inside `drafts/<slug>/article.json` (`body_html`):
- **TOC (`toc`)**: Every major `<h2 id="sec-1">`, `<h2 id="sec-2">`, ... MUST have a matching entry in the `toc` array.
- **Quotes (`<blockquote>`)**: Pull standout aphorisms or cited quotes into `<blockquote><p>...</p></blockquote>`.
- **Callouts (`<div class="callout">`)**: Highlight core theses, warnings, or paradigm-shift realizations.
- **Exercises / Checklists (`<div class="protocol-box">`)**: Wrap actionable protocols, daily routines, journaling prompts, or step-by-step frameworks in `<div class="protocol-box"><h3>...</h3>...</div>`.
- **Comparisons / 2–4 Card Matrices (`<div class="game-grid">`)**: When an article defines 2–4 archetypes, pillars, or rules, use `<div class="game-grid"><div class="game-card"><div class="game-card-title">...</div><p>...</p></div></div>`.
- **Code & Prompts (`<div class="code-wrap">`)**: For AI articles, keep copyable prompts and CLI commands in `<div class="code-wrap">` with a working `کپی` button, followed by a brief Persian explanation when helpful.

---

## Stage 5: Final Fidelity & Quality Audit

Before calling `python tools/publish_article.py drafts/<slug>/article.json`, verify every item:
- [ ] **Completeness**: Every section, list item, exercise, and closing note from `source.md` is translated (zero skipped parts).
- [ ] **Accuracy**: No hallucinated statistics, quotes, or claims not present in the original.
- [ ] **Readability**: Read the opening 3 paragraphs and closing 2 paragraphs aloud mentally — do they flow like native Persian?
- [ ] **Consistency**: Key concepts use the exact same Persian terminology throughout.
- [ ] **Media & Links**: All image paths (`images/img_01.jpg`, ...) exist on disk, have Persian `alt` text, and `image_count` + `cover_image` in `article.json` match actual files.
- [ ] **Metadata & X Posts**: `title`, `summary`, `read_time`, `date_fa`, `toc`, and all 3 `x_posts` formats (`single_tweet`, `thread`, `quote_tweet`) are filled with zero `TODO` placeholders left.
