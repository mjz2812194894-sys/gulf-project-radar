import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from gulf_radar.collectors import build_collectors
from gulf_radar.collectors.rss import RssCollector, parse_date, parse_feed
from gulf_radar.collectors.x_search import parse_x_signals, response_output_text, signals_to_items
from gulf_radar.config import load_config
from gulf_radar.filtering import keep_text

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "feed.xml"


def test_rss_parser_keeps_industrial_gulf_items_only():
    config = load_config(ROOT)
    items = parse_feed(FIXTURE.read_bytes(), "Example")
    assert len(items) == 3
    assert parse_date(items[0].published or "") == "2024-06-17" or items[0].published == "2024-06-17"
    collector = RssCollector({"feeds": [{"name": "Example", "url": "fixture", "enabled": True}]}, config, fetch=lambda url, cfg: FIXTURE.read_bytes())
    kept = collector.collect()
    assert [item.url for item in kept] == ["https://example.com/jubail-epc"]


def test_keyword_filter():
    config = load_config(ROOT)
    assert keep_text("EPC awarded for a plant in Jubail", config)
    assert not keep_text("EPC awarded for a plant in Houston", config)
    assert not keep_text("A parade in Muscat", config)


def test_unknown_collector_is_rejected():
    with pytest.raises(ValueError, match="Unknown collector"):
        build_collectors({"collectors": [{"type": "carrier-pigeon", "enabled": True}]})


def test_x_search_parser_drops_items_without_urls():
    payload = json.dumps(
        {
            "items": [
                {
                    "text": "EPC awarded for a chemical plant in Jubail.",
                    "url": "https://x.com/example/status/1",
                    "author": "example",
                    "posted_date": "2024-06-17",
                },
                {
                    "text": "A refinery update in Duqm with no link.",
                    "url": "",
                    "author": "example",
                    "posted_date": "2024-06-18",
                },
            ]
        }
    )
    response = SimpleNamespace(
        output_text="",
        output=[
            SimpleNamespace(content=[SimpleNamespace(text=payload)]),
        ],
    )
    text = response_output_text(response)
    items = signals_to_items(parse_x_signals(text), load_config(ROOT))
    assert len(items) == 1
    assert items[0].url.endswith("/1")
    assert items[0].source_type == "x"
    assert items[0].published == "2024-06-17"
