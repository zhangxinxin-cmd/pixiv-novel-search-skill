# Pixiv Workflow Notes

Use this reference when the main workflow needs browser capture, authentication, or troubleshooting.

## Access Model

Pixiv novel search behavior depends on login state, account settings, language, R-18 visibility, Premium status, and current front-end implementation. Prefer user-visible browser pages over assuming that an anonymous request sees the same results.

Allowed approaches:

- Generate Pixiv search URLs and let the user browse in their account.
- Parse HTML saved from the user's authenticated browser session.
- Parse JSON copied from browser devtools or exported by the user.
- Use cookies only when the user explicitly provides them for their own account.

Avoid:

- Circumventing login, age gates, blocked content, or paywalled/Premium-only features.
- Bulk scraping large result sets.
- Downloading or reproducing full novel bodies unless the user provides the text and the use is clearly allowed.

## Capturing Search Results

If live fetch is blocked or returns empty data:

1. Run `python scripts/pixiv_novel_search.py url --query "..." --mode tag`.
2. Open the URL in a logged-in browser.
3. Apply Pixiv UI filters such as genre, language, original works, or text length.
4. Save the page as HTML, or copy the JSON response from the Network panel if available.
5. Run `python scripts/pixiv_novel_search.py search --input saved.html --format markdown`.

## Capturing Related Works

For related works from a selected novel:

1. Open the selected Pixiv novel page.
2. Scroll until related/recommended works are visible if Pixiv lazy-loads them.
3. Save the page HTML or copy the related/recommendation JSON response.
4. Run `python scripts/pixiv_novel_search.py related --input saved.html --selected-id NOVEL_ID`.

If the user only provides a novel URL, extract the `id` query parameter and try `related --novel-id`.

## Interpreting Results

The helper extracts likely novel records from Pixiv JSON/HTML recursively. If Pixiv changes field names, inspect the saved JSON and patch `normalise_novel()` in `scripts/pixiv_novel_search.py`.

Prefer these summary fields:

- title
- author/user name
- Pixiv novel ID and URL
- tags
- bookmark count
- text/character count
- create/update date
- short caption/description excerpt

Do not infer story quality from bookmark count alone. If ranking locally, describe the ranking method.
