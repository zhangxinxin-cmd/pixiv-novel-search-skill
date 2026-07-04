#!/usr/bin/env python3
"""Pixiv novel search helper.

Build Pixiv novel search URLs, parse saved Pixiv HTML/JSON, optionally fetch
with user-provided cookies, filter/sort results, and format concise summaries.
"""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable


BASE_URL = "https://www.pixiv.net"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ORDER_PARAMS = {
    "newest": "date_d",
    "oldest": "date",
    "popular": "popular_d",
}

MODE_PARAMS = {
    "tag": "s_tag",
    "exact-tag": "s_tag_full",
    "text": "s_tc",
}


@dataclass
class Novel:
    id: str
    title: str
    user_name: str = ""
    user_id: str = ""
    tags: tuple[str, ...] = ()
    bookmark_count: int | None = None
    view_count: int | None = None
    text_count: int | None = None
    date: str = ""
    url: str = ""
    description: str = ""
    x_restrict: int | None = None
    raw_keys: tuple[str, ...] = ()


def build_search_url(query: str, mode: str, order: str, page: int) -> str:
    params = {
        "word": query,
        "s_mode": MODE_PARAMS[mode],
        "order": ORDER_PARAMS[order],
        "p": str(page),
    }
    if mode in {"tag", "exact-tag"}:
        path = "/novel/tags/" + urllib.parse.quote(query, safe="")
        return BASE_URL + path + "?" + urllib.parse.urlencode(params)
    return BASE_URL + "/novel/search.php?" + urllib.parse.urlencode(params)


def build_ajax_search_url(query: str, mode: str, order: str, page: int) -> str:
    path = "/ajax/search/novels/" + urllib.parse.quote(query, safe="")
    params = {
        "word": query,
        "s_mode": MODE_PARAMS[mode],
        "order": ORDER_PARAMS[order],
        "mode": "all",
        "p": str(page),
    }
    return BASE_URL + path + "?" + urllib.parse.urlencode(params)


def build_related_urls(novel_id: str, limit: int) -> list[str]:
    encoded = urllib.parse.quote(str(novel_id), safe="")
    return [
        f"{BASE_URL}/ajax/novel/{encoded}",
        f"{BASE_URL}/ajax/novel/{encoded}/recommend/init?limit={limit}",
        f"{BASE_URL}/novel/show.php?id={encoded}",
    ]


def read_cookie_file(path: str) -> str:
    text = Path(path).read_text(encoding="utf-8", errors="replace").strip()
    if "\t" not in text:
        return text

    parts: list[str] = []
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        cols = line.split("\t")
        if len(cols) >= 7:
            parts.append(f"{cols[5]}={cols[6]}")
    return "; ".join(parts)


def fetch_text(url: str, cookie: str = "", timeout: int = 20) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 pixiv-novel-search-skill/1.0",
        "Accept": "text/html,application/json;q=0.9,*/*;q=0.8",
        "Referer": BASE_URL + "/",
    }
    if cookie:
        headers["Cookie"] = cookie
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        charset = response.headers.get_content_charset() or "utf-8"
        return response.read().decode(charset, errors="replace")


def load_input(path: str) -> Any:
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    stripped = text.lstrip()
    if stripped.startswith("{") or stripped.startswith("["):
        return json.loads(text)
    return parse_html_payloads(text)


def parse_html_payloads(text: str) -> list[Any]:
    payloads: list[Any] = []

    for pattern in [
        r'id=["\']meta-preload-data["\'][^>]*content=(["\'])(.*?)\1',
        r'content=(["\'])(.*?)\1[^>]*id=["\']meta-preload-data["\']',
    ]:
        for match in re.finditer(pattern, text, flags=re.DOTALL | re.IGNORECASE):
            decoded = html.unescape(match.group(2))
            payloads.extend(load_json_candidate(decoded))

    next_data = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        text,
        flags=re.DOTALL | re.IGNORECASE,
    )
    if next_data:
        payloads.extend(load_json_candidate(html.unescape(next_data.group(1))))

    for match in re.finditer(r'data-items=(["\'])(.*?)\1', text, flags=re.DOTALL):
        payloads.extend(load_json_candidate(html.unescape(match.group(2))))

    if not payloads:
        payloads.append({"html_text": text})
    return payloads


def load_json_candidate(text: str) -> list[Any]:
    try:
        return [json.loads(text)]
    except json.JSONDecodeError:
        return []


def walk_json(value: Any) -> Iterable[Any]:
    yield value
    if isinstance(value, dict):
        for item in value.values():
            yield from walk_json(item)
    elif isinstance(value, list):
        for item in value:
            yield from walk_json(item)


def as_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(str(value).replace(",", ""))
    except ValueError:
        return None


def as_text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return str(value)


def strip_markup(value: str) -> str:
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<[^>]+>", " ", value)
    value = html.unescape(value)
    return re.sub(r"\s+", " ", value).strip()


def extract_tags(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, dict):
        if "tags" in value:
            return extract_tags(value["tags"])
        values = value.values()
    elif isinstance(value, list):
        values = value
    else:
        return (as_text(value),) if as_text(value) else ()

    tags: list[str] = []
    for item in values:
        if isinstance(item, str):
            tags.append(item)
        elif isinstance(item, dict):
            tag = item.get("tag") or item.get("name") or item.get("romaji") or item.get("translation")
            if tag:
                tags.append(as_text(tag))
    return tuple(dict.fromkeys(tag for tag in tags if tag))


def first_value(obj: dict[str, Any], names: Iterable[str]) -> Any:
    for name in names:
        if name in obj and obj[name] not in (None, ""):
            return obj[name]
    return None


def normalise_novel(obj: Any) -> Novel | None:
    if not isinstance(obj, dict):
        return None

    title = first_value(obj, ["title", "novelTitle", "workTitle"])
    novel_id = first_value(obj, ["id", "novelId", "workId"])
    if not title or not novel_id:
        return None

    if "illustType" in obj and as_text(obj.get("illustType")) not in {"2", "novel"}:
        return None

    user = obj.get("user") if isinstance(obj.get("user"), dict) else {}
    user_name = (
        first_value(obj, ["userName", "authorName", "user_name", "author"])
        or first_value(user, ["name", "userName"])
        or ""
    )
    user_id = first_value(obj, ["userId", "authorId", "user_id"]) or first_value(user, ["id", "userId"]) or ""
    tags = extract_tags(obj.get("tags") or obj.get("tagList"))
    description = first_value(obj, ["description", "caption", "comment", "abstract", "summary"]) or ""
    date = first_value(obj, ["createDate", "uploadDate", "updateDate", "date", "createdAt"]) or ""
    url = first_value(obj, ["url", "novelUrl", "workUrl"]) or ""
    if isinstance(url, str) and url.startswith("/"):
        url = BASE_URL + url
    if not isinstance(url, str) or "pixiv.net/novel/" not in url:
        url = f"{BASE_URL}/novel/show.php?id={novel_id}"

    return Novel(
        id=as_text(novel_id),
        title=strip_markup(as_text(title)),
        user_name=strip_markup(as_text(user_name)),
        user_id=as_text(user_id),
        tags=tags,
        bookmark_count=as_int(first_value(obj, ["bookmarkCount", "bookmarks", "bookmark_count", "bookmarkTotal"])),
        view_count=as_int(first_value(obj, ["viewCount", "views", "view_count"])),
        text_count=as_int(first_value(obj, ["textCount", "characterCount", "charCount", "wordCount", "textLength"])),
        date=as_text(date),
        url=as_text(url),
        description=strip_markup(as_text(description)),
        x_restrict=as_int(obj.get("xRestrict")),
        raw_keys=tuple(sorted(str(key) for key in obj.keys())[:20]),
    )


def collect_novels(payload: Any) -> list[Novel]:
    found: dict[str, Novel] = {}
    for node in walk_json(payload):
        novel = normalise_novel(node)
        if novel and novel.id not in found:
            found[novel.id] = novel
    return list(found.values())


def filter_novels(novels: list[Novel], include: list[str], exclude: list[str]) -> list[Novel]:
    def has_tag(novel: Novel, needle: str) -> bool:
        needle_l = needle.casefold()
        return any(needle_l in tag.casefold() for tag in novel.tags)

    filtered = novels
    for tag in include:
        filtered = [novel for novel in filtered if has_tag(novel, tag)]
    for tag in exclude:
        filtered = [novel for novel in filtered if not has_tag(novel, tag)]
    return filtered


def parse_date_key(value: str) -> float:
    if not value:
        return 0.0
    for fmt in [
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d",
    ]:
        try:
            return datetime.strptime(value.replace("Z", "+0000"), fmt).timestamp()
        except ValueError:
            pass
    return 0.0


def sort_novels(novels: list[Novel], sort: str) -> list[Novel]:
    if sort == "none":
        return novels
    if sort == "bookmarks":
        return sorted(novels, key=lambda n: n.bookmark_count or 0, reverse=True)
    if sort == "views":
        return sorted(novels, key=lambda n: n.view_count or 0, reverse=True)
    if sort == "length":
        return sorted(novels, key=lambda n: n.text_count or 0, reverse=True)
    if sort == "date":
        return sorted(novels, key=lambda n: parse_date_key(n.date), reverse=True)
    if sort == "title":
        return sorted(novels, key=lambda n: n.title.casefold())
    raise ValueError(f"Unsupported sort: {sort}")


def truncate(text: str, length: int = 180) -> str:
    if len(text) <= length:
        return text
    return text[: length - 1].rstrip() + "..."


def format_markdown(novels: list[Novel]) -> str:
    lines: list[str] = []
    for index, novel in enumerate(novels, 1):
        counts: list[str] = []
        if novel.bookmark_count is not None:
            counts.append(f"{novel.bookmark_count} bookmarks")
        if novel.view_count is not None:
            counts.append(f"{novel.view_count} views")
        if novel.text_count is not None:
            counts.append(f"{novel.text_count} chars")
        if novel.date:
            counts.append(novel.date)
        tags = ", ".join(novel.tags[:12]) if novel.tags else "no tags parsed"
        lines.append(f"{index}. **{novel.title}**")
        lines.append(f"   Author: {novel.user_name or 'unknown'}")
        lines.append(f"   URL: {novel.url}")
        lines.append(f"   Tags: {tags}")
        if counts:
            lines.append(f"   Stats: {'; '.join(counts)}")
        if novel.description:
            lines.append(f"   Note: {truncate(novel.description)}")
    return "\n".join(lines)


def format_table(novels: list[Novel]) -> str:
    rows = ["#\tID\tTitle\tAuthor\tBookmarks\tChars\tURL"]
    for index, novel in enumerate(novels, 1):
        rows.append(
            "\t".join(
                [
                    str(index),
                    novel.id,
                    novel.title,
                    novel.user_name,
                    "" if novel.bookmark_count is None else str(novel.bookmark_count),
                    "" if novel.text_count is None else str(novel.text_count),
                    novel.url,
                ]
            )
        )
    return "\n".join(rows)


def emit(novels: list[Novel], output_format: str) -> None:
    if output_format == "json":
        print(json.dumps([asdict(novel) for novel in novels], ensure_ascii=False, indent=2))
    elif output_format == "markdown":
        print(format_markdown(novels))
    elif output_format == "table":
        print(format_table(novels))
    else:
        raise ValueError(f"Unsupported format: {output_format}")


def resolve_cookie(args: argparse.Namespace) -> str:
    if getattr(args, "cookie", ""):
        return args.cookie
    if getattr(args, "cookie_file", ""):
        return read_cookie_file(args.cookie_file)
    return ""


def command_url(args: argparse.Namespace) -> int:
    print(build_search_url(args.query, args.mode, args.order, args.page))
    return 0


def command_search(args: argparse.Namespace) -> int:
    if args.input:
        payload = load_input(args.input)
    else:
        url = build_ajax_search_url(args.query, args.mode, args.order, args.page)
        try:
            payload = json.loads(fetch_text(url, resolve_cookie(args), args.timeout))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"Fetch failed: {exc}", file=sys.stderr)
            print("Open this URL in a logged-in browser and save the page if needed:", file=sys.stderr)
            print(build_search_url(args.query, args.mode, args.order, args.page), file=sys.stderr)
            return 2

    novels = collect_novels(payload)
    novels = filter_novels(novels, args.tag, args.exclude_tag)
    novels = sort_novels(novels, args.sort)
    emit(novels[: args.limit], args.format)
    return 0


def command_related(args: argparse.Namespace) -> int:
    payloads: list[Any] = []
    selected_id = args.selected_id or args.novel_id

    if args.input:
        payloads.append(load_input(args.input))
    elif args.novel_id:
        errors: list[str] = []
        for url in build_related_urls(args.novel_id, args.limit):
            try:
                text = fetch_text(url, resolve_cookie(args), args.timeout)
                stripped = text.lstrip()
                payloads.append(json.loads(text) if stripped.startswith("{") or stripped.startswith("[") else parse_html_payloads(text))
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
                errors.append(f"{url}: {exc}")
        if not payloads:
            print("Fetch failed for all related-work URLs.", file=sys.stderr)
            for error in errors:
                print(error, file=sys.stderr)
            return 2
    else:
        print("Provide --novel-id or --input.", file=sys.stderr)
        return 2

    novels = collect_novels(payloads)
    if selected_id:
        novels = [novel for novel in novels if novel.id != str(selected_id)]
    novels = filter_novels(novels, args.tag, args.exclude_tag)
    novels = sort_novels(novels, args.sort)
    emit(novels[: args.limit], args.format)
    return 0


def add_common_result_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--tag", action="append", default=[], help="Require tag substring; repeatable.")
    parser.add_argument("--exclude-tag", action="append", default=[], help="Exclude tag substring; repeatable.")
    parser.add_argument("--sort", choices=["none", "bookmarks", "views", "length", "date", "title"], default="none")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--format", choices=["markdown", "json", "table"], default="markdown")


def add_fetch_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--cookie", default="", help="Raw Cookie header value supplied by the user.")
    parser.add_argument("--cookie-file", default="", help="Raw Cookie header file or Netscape cookie file.")
    parser.add_argument("--timeout", type=int, default=20)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Pixiv novel search helper")
    subparsers = parser.add_subparsers(dest="command", required=True)

    url_parser = subparsers.add_parser("url", help="Build a Pixiv novel search URL.")
    url_parser.add_argument("--query", required=True)
    url_parser.add_argument("--mode", choices=sorted(MODE_PARAMS), default="tag")
    url_parser.add_argument("--order", choices=sorted(ORDER_PARAMS), default="newest")
    url_parser.add_argument("--page", type=int, default=1)
    url_parser.set_defaults(func=command_url)

    search_parser = subparsers.add_parser("search", help="Search live Pixiv or parse saved search HTML/JSON.")
    search_parser.add_argument("--query", default="")
    search_parser.add_argument("--input", default="", help="Saved Pixiv HTML or JSON response.")
    search_parser.add_argument("--mode", choices=sorted(MODE_PARAMS), default="tag")
    search_parser.add_argument("--order", choices=sorted(ORDER_PARAMS), default="newest")
    search_parser.add_argument("--page", type=int, default=1)
    add_common_result_args(search_parser)
    add_fetch_args(search_parser)
    search_parser.set_defaults(func=command_search)

    related_parser = subparsers.add_parser("related", help="Fetch or parse related works for a selected novel.")
    related_parser.add_argument("--novel-id", default="")
    related_parser.add_argument("--selected-id", default="", help="Selected novel ID to remove from parsed related results.")
    related_parser.add_argument("--input", default="", help="Saved selected novel page HTML or JSON response.")
    add_common_result_args(related_parser)
    add_fetch_args(related_parser)
    related_parser.set_defaults(func=command_related)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
