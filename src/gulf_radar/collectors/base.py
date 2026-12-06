"""Collector interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class RawItem:
    id: str
    source_type: str
    source_name: str
    title: str
    url: str
    published: str | None
    text: str
    demo_extraction: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = {
            "id": self.id,
            "source_type": self.source_type,
            "source_name": self.source_name,
            "title": self.title,
            "url": self.url,
            "published": self.published,
            "text": self.text,
        }
        if self.demo_extraction is not None:
            payload["demo_extraction"] = self.demo_extraction
        return payload

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> RawItem:
        return cls(
            id=str(data.get("id") or ""),
            source_type=str(data.get("source_type") or "news"),
            source_name=str(data.get("source_name") or ""),
            title=str(data.get("title") or ""),
            url=str(data.get("url") or ""),
            published=data.get("published") or None,
            text=str(data.get("text") or ""),
            demo_extraction=data.get("demo_extraction"),
        )

    def blob(self) -> str:
        return "\n".join(part for part in (self.title, self.text, self.source_name) if part)


REGISTRY: dict[str, type[Collector]] = {}


def register(cls: type[Collector]) -> type[Collector]:
    REGISTRY[cls.name] = cls
    return cls


class Collector(ABC):
    name = "base"
    requires_api = False

    def __init__(self, block: dict[str, Any], config: dict[str, Any]) -> None:
        self.block = block
        self.config = config

    @abstractmethod
    def collect(self) -> list[RawItem]:
        raise NotImplementedError
