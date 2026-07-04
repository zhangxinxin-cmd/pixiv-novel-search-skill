# Pixiv Novel Search Skill

Codex skill for searching and exploring Pixiv novels. It supports keyword/tag search, tag filtering, local sorting, concise result summaries, and related works from a selected Pixiv novel page or novel ID.

## Install

```powershell
npx skills add zhangxinxin-cmd/pixiv-novel-search-skill --skill pixiv-novel-search
```

Install all skills from this repository:

```powershell
npx skills add zhangxinxin-cmd/pixiv-novel-search-skill --all
```

## Usage

Ask Codex with the skill name:

```text
$pixiv-novel-search Search Pixiv novels tagged "tag1 tag2", sort by bookmarks, and summarize the top 10.
```

Or run the helper script from the skill directory:

```powershell
python scripts\pixiv_novel_search.py url --query "keyword" --mode tag --order newest --page 1
python scripts\pixiv_novel_search.py search --query "keyword" --mode exact-tag --order popular --sort bookmarks --limit 10 --format markdown
python scripts\pixiv_novel_search.py search --input saved-pixiv-page.html --tag "tag1" --exclude-tag "tag2" --sort bookmarks --format markdown
python scripts\pixiv_novel_search.py related --novel-id 12345678 --limit 12 --format markdown
python scripts\pixiv_novel_search.py related --input selected-novel-page.html --selected-id 12345678 --format json
```

## Search Modes

- `tag`: tag-centric Pixiv search.
- `exact-tag`: exact tag search.
- `text`: body/text keyword search.

## Notes

Pixiv results depend on login state, account settings, language filters, R-18 visibility, Premium availability, and current Pixiv front-end behavior. If live fetching is incomplete, generate a URL, open it in a logged-in browser, save the page HTML or copy the JSON response, then parse it with `--input`.

This skill does not bypass Pixiv authentication, age gates, paywalls, rate limits, robots controls, or privacy restrictions.
