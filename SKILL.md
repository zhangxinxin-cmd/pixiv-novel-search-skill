---
name: pixiv-novel-search
description: Search and explore Pixiv novels. Use when a user wants Pixiv novel keyword search, tag filtering, sort/order control, concise result summaries, or related/recommended works from a selected Pixiv novel page or novel ID. Supports browser-assisted workflows, Pixiv search URLs, saved HTML/JSON parsing, and cookie-authenticated requests when the user has legitimate access.
---

# Pixiv Novel Search

## Overview

Use this skill to help users search Pixiv novels, filter by tags, rank results, summarize result metadata, and inspect related works for a selected novel. Prefer browser-assisted access when login, age gates, language settings, or anti-bot controls affect results.

Do not bypass Pixiv authentication, paywalls, age restrictions, robots controls, rate limits, or user privacy. Summarize metadata and short descriptions; do not reproduce full novel text unless the user provided it and the use is clearly allowed.

## Quick Start

Use the bundled helper for deterministic URL building, parsing, filtering, sorting, and output formatting:

```bash
python scripts/pixiv_novel_search.py url --query "keyword" --mode tag --order newest --page 1
python scripts/pixiv_novel_search.py search --query "keyword" --tag "tag1" --exclude-tag "tag2" --order popular --limit 10 --format markdown
python scripts/pixiv_novel_search.py search --input saved-pixiv-page.html --tag "tag1" --sort bookmarks --format markdown
python scripts/pixiv_novel_search.py related --novel-id 12345678 --limit 12 --format markdown
python scripts/pixiv_novel_search.py related --input selected-novel-page.html --selected-id 12345678 --format json
```

If running from this skill directory is inconvenient, call the script by absolute path.

## Workflow

1. Clarify the search target only if needed: keyword, required tags, excluded tags, sorting preference, result count, language/genre constraints, and whether R-18 content is in scope.
2. Build a Pixiv search URL with `url` when the user wants to browse manually or needs to log in through the browser.
3. Use `search` for result extraction:
   - Prefer `--input saved.html` or `--input response.json` when the user can export or save a page from their authenticated browser session.
   - Use `--cookie` or `--cookie-file` only when the user explicitly provides session cookies and has legitimate access.
   - If live fetch fails, give the generated search URL and ask the user to open/save the page.
4. Present concise result summaries: title, author, tags, bookmark count, text length, update/post date, Pixiv URL, and a one-sentence metadata-based note.
5. When the user selects a result, use `related --novel-id` or parse the selected novel page with `related --input`. Return related works with the same concise summary fields.

## Search Semantics

- Treat `--query` as the Pixiv search term.
- Use `--mode tag` for tag-centric search, `--mode exact-tag` for exact tag search, and `--mode text` when the user wants body/text keyword search.
- Use `--tag` and `--exclude-tag` as post-filters; Pixiv's own query syntax and ranking may change, so do not rely only on URL parameters for filtering.
- Use `--order newest`, `oldest`, or `popular` for Pixiv-side ordering where available. Popularity sorting may require Pixiv Premium or may be unavailable for the current account; in that case use local `--sort bookmarks` on parsed results and say it is a local approximation.

## Browser-Assisted Use

Read `references/pixiv-workflow.md` when a task requires login, saved page capture, current page extraction, related works from an already open Pixiv page, or troubleshooting empty results.

Typical browser fallback:

1. Generate the URL.
2. Have the user open it in a logged-in Pixiv browser session, apply Pixiv UI filters, and save the page HTML or copy the relevant JSON response.
3. Run `search --input` or `related --input` on that saved artifact.

## Output Rules

- Keep output compact unless the user asks for a long list.
- Include direct Pixiv URLs for each result.
- Label local ranking as local sorting when using parsed data rather than Pixiv server ordering.
- Mention when results may be incomplete because of login state, language filters, R-18 visibility, blocked network access, or Pixiv UI/API changes.
