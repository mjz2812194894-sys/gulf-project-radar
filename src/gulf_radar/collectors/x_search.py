"""Collect project signals from X via the Grok API x_search tool."""

from __future__ import annotations

import hashlib
import json
import os
from typing import Any

from gulf_radar.collectors.base import Collector, RawItem, register
from gulf_radar.filtering import keep_text

X_SIGNAL_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["items"],
    "properties": {
        "items": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["text", "url", "author", "posted_date"],
                "properties": {
                    "text": {"type": "string"},
                    "url": {"type": "string"},
                    "author": {"type": "string"},
                    "posted_date": {"type": "string"},
                },
            },
        }
    },
}


def x_search_prompt(queries: list[str]) -> str:
    lines = "\n".join(f"- {query}" for query in queries)
    return (
        "Search X for recent posts about industrial construction in Saudi Arabia or Oman: "
        "plants, factories, warehouses, EPC awards, and steel-structure packages. "
        "Use these queries as a starting point:\n"
        f"{lines}\n"
        "Return only posts that name a specific project or contract. "
        "Copy the post text, the post URL, the author handle, and the posted date as YYYY-MM-DD. "
        "Do not invent URLs or projects. If you cannot find a URL, use an empty string."
    )


def response_output_text(response: Any) -> str:
    direct = getattr(response, "output_text", None)
    if isinstance(direct, str) and direct.strip():
        return direct
    chunks: list[str] = []
    for item in getattr(response, "output", []) or []:
        content = getattr(item, "content", None)
        if content is None and isinstance(item, dict):
            content = item.get("content")
        for part in content or []:
            text = getattr(part, "text", None)
            if text is None and isinstance(part, dict):
                text = part.get("text")
            if text:
                chunks.append(str(text))
    return "\n".join(chunks)


def parse_x_signals(payload: str) -> list[dict[str, str]]:
    raw = payload.strip()
    if raw.startswith("```"):
        raw = raw.strip("`")
        if raw.lower().startswith("json"):
            raw = raw[4:]
        raw = raw.strip()
    data = json.loads(raw)
    items = data.get("items") if isinstance(data, dict) else None
    if not isinstance(items, list):
        raise ValueError("X search response did not contain an items list")
    parsed: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        parsed.append(
            {
                "text": str(item.get("text") or "").strip(),
                "url": str(item.get("url") or "").strip(),
                "author": str(item.get("author") or "").strip(),
                "posted_date": str(item.get("posted_date") or "").strip(),
            }
        )
    return parsed


def signals_to_items(signals: list[dict[str, str]], config: dict[str, Any]) -> list[RawItem]:
    items: list[RawItem] = []
    for signal in signals:
        text = signal.get("text") or ""
        url = signal.get("url") or ""
        if not text or not url.startswith(("http://", "https://")):
            continue
        if not keep_text(text, config):
            continue
        digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:10]
        published = signal.get("posted_date") or None
        if published and len(published) >= 10:
            published = published[:10]
        items.append(
            RawItem(
                id=f"x-{digest}",
                source_type="x",
                source_name=signal.get("author") or "X",
                title=text.split("\n", 1)[0][:180],
                url=url,
                published=published,
                text=text,
            )
        )
    return items


@register
class XSearchCollector(Collector):
    name = "x_search"
    requires_api = True

    def collect(self) -> list[RawItem]:
        from gulf_radar.grok import make_client, model_name

        queries = [str(query) for query in self.block.get("queries") or []]
        if not queries:
            return []
        tool: dict[str, Any] = {"type": "x_search"}
        handles = [str(handle).lstrip("@") for handle in self.block.get("allowed_x_handles") or [] if str(handle).strip()]
        if handles:
            tool["allowed_x_handles"] = handles[:20]
        lookback = self.block.get("lookback_days")
        if lookback:
            from datetime import date, timedelta

            end = date.today()
            start = end - timedelta(days=int(lookback))
            # x_search to_date is exclusive.
            tool["from_date"] = start.isoformat()
            tool["to_date"] = (end + timedelta(days=1)).isoformat()
        client = make_client()
        response = client.responses.create(
            model=model_name(),
            input=[{"role": "user", "content": x_search_prompt(queries)}],
            tools=[tool],
            text={
                "format": {
                    "type": "json_schema",
                    "name": "x_signals",
                    "schema": X_SIGNAL_SCHEMA,
                }
            },
        )
        text = response_output_text(response)
        if not text.strip():
            raise RuntimeError("Grok x_search returned no text to parse")
        return signals_to_items(parse_x_signals(text), self.config)


def api_key_present() -> bool:
    return bool(os.getenv("XAI_API_KEY"))
