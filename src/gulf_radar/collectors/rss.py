"""RSS and Atom-ish feed collector. Parsing uses the standard library."""

from __future__ import annotations

import hashlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import Any, Callable

from gulf_radar.collectors.base import Collector, RawItem, register
from gulf_radar.filtering import keep_text

Fetch = Callable[[str, dict[str, Any]], bytes]


def default_fetch(url: str, config: dict[str, Any]) -> bytes:
    http = config.get("http") or {}
    timeout = float(http.get("timeout_seconds") or 20)
    agent = str(http.get("user_agent") or "GulfProjectRadar/0.1")
    request = urllib.request.Request(url, headers={"User-Agent": agent})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read()


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(node: ET.Element, names: set[str]) -> str:
    for child in list(node):
        if _local(child.tag) in names and child.text:
            return child.text.strip()
    return ""


def _strip_html(value: str) -> str:
    text = re.sub(r"(?is)<script.*?>.*?</script>", " ", value)
    text = re.sub(r"(?is)<style.*?>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", " ", text)
    text = re.sub(r"&amp;", "&", text)
    text = re.sub(r"&lt;", "<", text)
    text = re.sub(r"&gt;", ">", text)
    text = re.sub(r"&quot;", '"', text)
    text = re.sub(r"&#39;", "'", text)
    text = re.sub(r"&nbsp;", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_date(value: str) -> str | None:
    raw = value.strip()
    if not raw:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw):
        return raw
    try:
        parsed = parsedate_to_datetime(raw)
    except (TypeError, ValueError, IndexError):
        parsed = None
    if parsed is None:
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(raw.replace("Z", "+0000") if fmt.endswith("%z") else raw, fmt)
                break
            except ValueError:
                continue
    if parsed is None:
        return None
    return parsed.date().isoformat()


def parse_feed(xml_bytes: bytes, source_name: str) -> list[RawItem]:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise ValueError(f"{source_name} did not return XML: {exc}") from exc
    items: list[RawItem] = []
    for node in root.iter():
        if _local(node.tag) not in {"item", "entry"}:
            continue
        title = _strip_html(_child_text(node, {"title"}))
        link = _child_text(node, {"link"})
        if not link:
            for child in list(node):
                if _local(child.tag) == "link":
                    link = (child.attrib.get("href") or child.text or "").strip()
                    if link:
                        break
        description = _child_text(node, {"description", "summary", "encoded"})
        published = parse_date(_child_text(node, {"pubdate", "published", "updated", "date"}))
        text = _strip_html(description)
        if not title and not text:
            continue
        digest = hashlib.sha1(f"{link}|{title}".encode("utf-8")).hexdigest()[:10]
        items.append(
            RawItem(
                id=f"rss-{digest}",
                source_type="rss",
                source_name=source_name,
                title=title or text[:120],
                url=link,
                published=published,
                text=text or title,
            )
        )
    return items


@register
class RssCollector(Collector):
    name = "rss"
    requires_api = False

    def __init__(self, block: dict[str, Any], config: dict[str, Any], fetch: Fetch | None = None) -> None:
        super().__init__(block, config)
        self.fetch = fetch or default_fetch

    def collect(self) -> list[RawItem]:
        found: list[RawItem] = []
        for feed in self.block.get("feeds") or []:
            if not feed.get("enabled", True):
                continue
            url = str(feed.get("url") or "")
            name = str(feed.get("name") or url)
            payload = self.fetch(url, self.config)
            for item in parse_feed(payload, name):
                if item.url and keep_text(item.blob(), self.config):
                    found.append(item)
        return found
