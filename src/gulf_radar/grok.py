"""Thin client for the xAI Grok API (OpenAI-compatible endpoint)."""

from __future__ import annotations

import os
from typing import Any

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4.7"

EXTRACTION_INSTRUCTIONS = """You extract one industrial construction project from a source item about Saudi Arabia or Oman.

Rules:
- Use only facts stated in the item. If a field is not stated, return null. Never guess.
- project_name is a short name for the plant, factory, warehouse, or named package.
- stage must be one of: announced, land agreement, design, tender, awarded, under construction, operating. Use null if the item does not support one of these.
- package must be one of: EPC, steel structure, equipment, construction. Use null if the item does not name a package type.
- steel_tonnage_tonnes is metric tonnes of structural or pre-engineered steel ONLY when the source states that weight. Return null otherwise. Never infer tonnage from floor area, plot area, production capacity, investment, or building volume. Product capacity (tonnes of methanol, ammonia, cars, and so on) is not steel tonnage.
- investment_value is the figure in the source's own words, or null.
- investment_usd is a whole number of US dollars, or null. Set it only when the source states a US dollar amount. Do not convert riyals or other currencies. If the unit wording is ambiguous, return null for investment_usd and keep the printed phrase in investment_value.
- progress_note is a short stated progress fact (for example a completion percentage), or null.
- notes is null unless the source itself contains a caveat the record should keep.
- summary is one or two sentences paraphrasing the stated facts, not a copy of the article.
"""


def model_name() -> str:
    return os.getenv("XAI_MODEL") or DEFAULT_MODEL


def make_client() -> Any:
    from openai import OpenAI

    key = os.getenv("XAI_API_KEY")
    if not key:
        raise RuntimeError("XAI_API_KEY is not set. Run with --demo, or add the key to .env.")
    return OpenAI(api_key=key, base_url=os.getenv("XAI_BASE_URL") or DEFAULT_BASE_URL)


def extract_payload(client: Any, title: str, text: str, url: str) -> str:
    from gulf_radar.models import extraction_schema

    user = f"Source URL: {url}\nTitle: {title}\n\n{text}"
    response = client.chat.completions.create(
        model=model_name(),
        temperature=0,
        messages=[
            {"role": "system", "content": EXTRACTION_INSTRUCTIONS},
            {"role": "user", "content": user},
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "gulf_project",
                "strict": True,
                "schema": extraction_schema(),
            },
        },
    )
    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("Grok returned an empty extraction")
    return content
