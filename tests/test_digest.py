from datetime import date

from gulf_radar.dedup import deduplicate
from gulf_radar.digest import render_digest
from tests.test_dedup import project


def test_digest_lists_new_and_changed_projects():
    current = deduplicate(
        [
            project(
                "NEOM Green Hydrogen plant",
                id="sa-neom",
                stage="under construction",
                source_date="2026-03-26",
                progress_note="90 percent complete",
                source_url="https://nghc.com/news/example",
            ),
            project(
                "Ceer Electric Vehicle Manufacturing Complex",
                id="sa-ceer",
                stage="under construction",
                source_date="2024-03-07",
                source_url="https://www.pif.gov.sa/example",
            ),
        ]
    )
    previous = [
        project(
            "NEOM Green Hydrogen plant",
            id="sa-neom",
            stage="awarded",
            source_date="2023-06-30",
            progress_note=None,
            source_url="https://nghc.com/about/partners/",
        )
    ]
    text = render_digest(current, previous, on=date(2026, 12, 6), demo=True)
    assert "week ending 2026-12-06" in text
    assert "Ceer Electric Vehicle Manufacturing Complex" in text
    assert "90 percent complete" in text
    assert "awarded → under construction" in text
    assert "Undisclosed" in text
    assert "does not call the Grok API" in text
