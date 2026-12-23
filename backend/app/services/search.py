"""联网搜索：360 搜索优先（国内可用），失败回落 Bing，再回 DuckDuckGo；全失败则降级为直答。"""
import html
import logging
import re

import httpx

from ..config import settings
from ..schemas import SearchResult

log = logging.getLogger("app.search")

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/122.0 Safari/537.36"
)
HEADERS = {"User-Agent": UA, "Accept-Language": "zh-CN,zh;q=0.9"}

_TAG_RE = re.compile(r"<[^>]+>")


def _clean(raw: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(_TAG_RE.sub("", raw or ""))).strip()


def _so_block(block: str) -> SearchResult | None:
    m = re.search(r'class="res-title[^"]*"[\s\S]{0,400}?<a[^>]+href="([^"]+)"[^>]*>([\s\S]{0,300}?)</a>', block)
    if not m:
        return None
    url, title = m.group(1), _clean(m.group(2))
    if not title:
        return None
    desc = ""
    d = re.search(r'class="res-list-summary"[^>]*>([\s\S]{0,600}?)</', block) or re.search(
        r'<p[^>]*class="[^"]*res-desc[^"]*"[^>]*>([\s\S]{0,600}?)</p>', block
    )
    if d:
        desc = _clean(d.group(1))
    return SearchResult(title=title, url=url, snippet=desc[:200])


async def _so360(client: httpx.AsyncClient, query: str) -> list[SearchResult]:
    resp = await client.get("https://www.so.com/s", params={"q": query}, headers=HEADERS)
    resp.raise_for_status()
    out: list[SearchResult] = []
    for block in re.split(r'<li class="res-list', resp.text)[1:]:
        item = _so_block(block)
        if item:
            out.append(item)
        if len(out) >= settings.search_top_k:
            break
    return out


async def _bing(client: httpx.AsyncClient, query: str) -> list[SearchResult]:
    resp = await client.get(
        "https://www.bing.com/search",
        params={"q": query, "setlang": "zh-CN"},
        headers=HEADERS,
    )
    resp.raise_for_status()
    out: list[SearchResult] = []
    for block in re.split(r'<li class="b_algo"', resp.text)[1:]:
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>([\s\S]{0,300}?)</a>', block)
        if not m:
            continue
        desc = re.search(r"<p[^>]*>([\s\S]{0,600}?)</p>", block)
        out.append(
            SearchResult(
                title=_clean(m.group(2)),
                url=m.group(1),
                snippet=_clean(desc.group(1))[:200] if desc else "",
            )
        )
        if len(out) >= settings.search_top_k:
            break
    return out


async def _duckduckgo(client: httpx.AsyncClient, query: str) -> list[SearchResult]:
    resp = await client.get(
        "https://html.duckduckgo.com/html/", params={"q": query}, headers=HEADERS
    )
    resp.raise_for_status()
    out: list[SearchResult] = []
    pattern = re.compile(
        r'class="result__a"[^>]*href="([^"]+)"[^>]*>([\s\S]{0,300}?)</a>[\s\S]{0,600}?'
        r'class="result__snippet"[^>]*>([\s\S]{0,600}?)</a>'
    )
    for m in pattern.finditer(resp.text):
        url = m.group(1)
        if url.startswith("//duckduckgo.com/l/"):
            from urllib.parse import parse_qs, unquote, urlparse

            qs = parse_qs(urlparse("https:" + url).query)
            url = unquote(qs.get("uddg", [url])[0])
        out.append(
            SearchResult(
                title=_clean(m.group(2)),
                url=url,
                snippet=_clean(m.group(3))[:200],
            )
        )
        if len(out) >= settings.search_top_k:
            break
    return out


PROVIDERS = (("so360", _so360), ("bing", _bing), ("duckduckgo", _duckduckgo))


async def search_web(query: str) -> list[SearchResult]:
    """按提供方优先级依次尝试，任一命中即返回。"""
    if not settings.search_enabled or not query.strip():
        return []
    timeout = httpx.Timeout(settings.search_timeout)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
        for name, fn in PROVIDERS:
            try:
                results = await fn(client, query)
                # 过滤明显无关的兜底结果
                if results:
                    log.info("搜索命中 provider=%s count=%s", name, len(results))
                    return results[: settings.search_top_k]
            except Exception as exc:  # noqa: BLE001
                log.warning("搜索 provider=%s 失败: %s", name, exc)
    return []
